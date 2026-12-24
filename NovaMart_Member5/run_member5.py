"""Read-only NovaMart Member 5 reconciliation and reporting."""
import argparse
import csv
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parent
CENT = Decimal("0.01")
KEYS = ("order_id", "customer_id", "product_id", "store_id")
MEASURES = ("quantity", "unit_price", "discount", "gross_amount", "net_sales")


def money(x):
    n = Decimal(str(x))
    if not n.is_finite():
        raise ValueError("non-finite money value")
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def normal(x):
    return str(x).strip() if x is not None else ""


def read_csv(path, required=()):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = set(required) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        return list(reader)


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def check(name, expected, actual):
    return {"check": name, "expected": expected, "actual": actual,
            "status": "PASS" if expected == actual else "FAIL"}


def identity(row):
    return tuple(normal(row[k]) for k in (*KEYS, "order_date"))


def amount_signature(row):
    quantity = Decimal(str(row["quantity"]))
    if not quantity.is_finite() or quantity <= 0 or quantity != quantity.to_integral_value():
        raise ValueError("invalid quantity")
    return (quantity, money(row["unit_price"]), money(row["discount"]))


def reconcile(source, accepted, rejected, audit, target, db_rejects,
              loaded_includes_skipped=False):
    """Reconcile a batch's CSVs with its run log and current warehouse by business key."""
    ids = [normal(r["order_id"]) for r in accepted]
    source_by_id, target_by_id = defaultdict(list), defaultdict(list)
    for row in source:
        source_by_id[normal(row["order_id"])].append(row)
    for row in target:
        target_by_id[normal(row["order_id"])].append(row)

    checks = [
        check("source = accepted + rejected", len(source), len(accepted)+len(rejected)),
        check("accepted unique nonblank order IDs", len(accepted), len(set(ids)-{""})),
        check("audit source rows", len(source), int(audit["source_row_count"])),
        check("audit accepted rows", len(accepted), int(audit["valid_row_count"])),
        check("audit rejected rows", len(rejected), int(audit["rejected_row_count"])),
        check("warehouse rejected rows for selected run", len(rejected), db_rejects),
        check("rejections carry a reason", len(rejected), sum(bool(normal(r["rejection_reason"])) for r in rejected)),
    ]
    inserted, updated, skipped = (int(audit[k]) for k in
        ("inserted_count", "updated_count", "skipped_duplicate_count"))
    accounted = inserted + updated + skipped
    checks.append(check("accepted = inserted + updated + skipped", len(accepted), accounted))
    checks.append(check("nonnegative loading counters", True, min(inserted,updated,skipped)>=0))
    checks.append(check("audit loaded count", accounted if loaded_includes_skipped else inserted+updated,
                        int(audit["loaded_row_count"])))
    expected_total = Decimal("0")
    target_total = Decimal("0")
    row_discrepancies = []
    for row in accepted:
        oid = normal(row["order_id"])
        issues = []
        matched = target_by_id.get(oid, [])
        try:
            qty, price, discount = amount_signature(row)
            gross = money(qty * price)
            net = money(gross - discount)
            expected_total += net
            if price <= 0 or discount < 0 or discount > gross:
                issues.append("invalid accepted measures")
            if money(row["gross_amount"]) != gross or money(row["net_sales"]) != net:
                issues.append("transformation math mismatch")
            raw_match = False
            for raw in source_by_id.get(oid, []):
                try:
                    if identity(raw) == identity(row) and amount_signature(raw) == (qty,price,discount):
                        raw_match = True
                except (ValueError, InvalidOperation):
                    continue
            if not raw_match:
                issues.append("no matching source row")
            if len(matched) != 1:
                issues.append(f"warehouse matches: {len(matched)}")
            else:
                actual = matched[0]
                target_total += money(actual["net_sales"])
                if identity(row) != identity(actual):
                    issues.append("warehouse keys/date mismatch")
                if amount_signature(actual) != (qty,price,discount):
                    issues.append("warehouse input measures mismatch")
                if money(actual["gross_amount"]) != gross or money(actual["net_sales"]) != net:
                    issues.append("warehouse gross/net mismatch")
        except (ValueError, InvalidOperation, KeyError, TypeError) as err:
            issues.append(f"invalid data: {err}")
        if issues:
            row_discrepancies.append({"order_id": oid, "issue": "; ".join(issues)})
    checks.extend([
        check("accepted rows with source/warehouse discrepancies", 0, len(row_discrepancies)),
        check("selected batch expected net sales vs matched warehouse", money(expected_total), money(target_total)),
    ])
    return checks, row_discrepancies


def quality_summary(source, accepted, rejected):
    ids = [normal(r["order_id"]) for r in source]
    required = (*KEYS, "order_date", "quantity", "unit_price", "discount")
    return [
        {"metric":"source_rows","value":len(source)},
        {"metric":"valid_rows","value":len(accepted)},
        {"metric":"rejected_rows","value":len(rejected)},
        {"metric":"duplicate_order_id_rows_beyond_first","value":sum(n-1 for k,n in Counter(ids).items() if k and n>1)},
        {"metric":"rows_with_missing_mandatory_values","value":sum(any(not normal(r.get(k)) for k in required) for r in source)},
        {"metric":"valid_percentage","value":round(100*len(accepted)/len(source),2) if source else "N/A"},
    ]


def read_queries(path):
    # Query blocks are delimited by named markers; SQL statements contain no embedded semicolons.
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^-- ((?:Q|P)\d{2}) (.+)$", text, flags=re.MULTILINE)
    return [(parts[i], parts[i+1], parts[i+2].strip().rstrip(";")) for i in range(1,len(parts),3)]


def fetch(cursor, sql, params=None):
    cursor.execute(sql, params or ())
    return [dict(row) for row in cursor.fetchall()]


def export_reports(cursor, run_id, source, accepted, rejected, output, *, fixture=False,
                   loaded_includes_skipped=False):
    """Works with mysql-connector dictionary cursor or the included SQLite test adapter."""
    output.mkdir(parents=True, exist_ok=True)
    cursor.execute("SET @run_id = %s", (run_id,))
    audit_rows = fetch(cursor, "SELECT * FROM etl_run_log WHERE run_id=@run_id")
    if len(audit_rows) != 1:
        raise ValueError(f"Expected one audit record for run_id={run_id!r}, got {len(audit_rows)}")
    audit = audit_rows[0]
    if audit["status"] not in ("success","partial_success"):
        raise ValueError("Select a completed success or partial_success run for reconciliation.")
    target = fetch(cursor, "SELECT order_id,order_date,customer_id,product_id,store_id,quantity,unit_price,discount,gross_amount,net_sales FROM sales")
    db_rejects = int(fetch(cursor,"SELECT COUNT(*) AS n FROM rejected_records WHERE run_id=@run_id")[0]["n"])
    checks, discrepancies = reconcile(source,accepted,rejected,audit,target,db_rejects,loaded_includes_skipped)
    actual_run_rows = int(fetch(cursor,"SELECT COUNT(*) AS n FROM sales WHERE run_id=@run_id")[0]["n"])
    # Member 3 preserves the original insertion run_id for skipped rows; no updates allowed.
    if int(audit["updated_count"]) == 0:
        checks.append(check("actual target rows inserted by selected run", int(audit["inserted_count"]), actual_run_rows))
    write_csv(output/"reconciliation_report.csv", ["check","expected","actual","status"], checks)
    write_csv(output/"row_discrepancies.csv", ["order_id","issue"], discrepancies)
    write_csv(output/"data_quality_scorecard.csv", ["metric","value"], quality_summary(source,accepted,rejected))
    post = []
    for key,label,query in read_queries(ROOT/"sql/post_load_checks.sql"):
        count = int(fetch(cursor,query)[0]["issues"])
        post.append(check(f"{key} {label}",0,count))
    write_csv(output/"post_load_validation.csv", ["check","expected","actual","status"],post)
    for key,label,query in read_queries(ROOT/"sql/analytics_queries.sql"):
        rows = fetch(cursor,query)
        fields = [d[0] for d in cursor.description]
        write_csv(output/"sql_results"/f"{key}.csv",fields,rows)
    query = """
SELECT s.order_id,s.order_date,s.customer_id,c.customer_name,s.product_id,p.product_name,
p.category,s.store_id,st.store_name,st.city AS store_city,st.region,s.quantity,s.unit_price,
s.discount,s.gross_amount,s.net_sales,s.run_id
FROM sales s JOIN customers c ON s.customer_id=c.customer_id
JOIN products p ON s.product_id=p.product_id JOIN stores st ON s.store_id=st.store_id
ORDER BY s.order_id"""
    reporting = fetch(cursor,query)
    write_csv(output/"final_reporting_dataset.csv",[d[0] for d in cursor.description],reporting)
    checks.extend(post)
    failed = sum(c["status"]=="FAIL" for c in checks)
    recommendation = "failed" if failed else ("partial_success" if rejected else "success")
    write_csv(output/"member5_status_recommendation.csv",
              ["run_id","observed_pipeline_status","recommended_status","reason"],
              [{"run_id":run_id,"observed_pipeline_status":audit["status"],
                "recommended_status":recommendation,
                "reason":"QA discrepancies require investigation" if failed else
                ("Valid rows reconciled; rejected rows retained" if rejected else "All accepted rows reconciled; no rejects")}])
    write_csv(output/"member5_execution_summary.csv",
              ["run_id","environment","checks_passed","checks_failed","reporting_rows","qa_status"],
              [{"run_id":run_id,"environment":fixture if isinstance(fixture,str) else ("SQLite synthetic fixture" if fixture else "MySQL"),
                "checks_passed":len(checks)-failed,"checks_failed":failed,
                "reporting_rows":len(reporting),"qa_status":"FAIL" if failed else "PASS"}])
    return failed


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",required=True,type=Path)
    p.add_argument("--accepted",required=True,type=Path,help="Transformed accepted CSV, including gross/net sales")
    p.add_argument("--rejected",required=True,type=Path)
    p.add_argument("--run-id",required=True)
    p.add_argument("--output",required=True,type=Path,help="Fresh report directory for this run")
    p.add_argument("--loaded-includes-skipped", action="store_true",
                   help="Use if the team's audit defines loaded count to include skipped orders")
    args=p.parse_args()
    if args.output.exists() and any(args.output.iterdir()):
        p.error("Choose a fresh output directory to avoid mixing reports across runs.")
    source=read_csv(args.source,(*KEYS,"order_date","quantity","unit_price","discount"))
    accepted=read_csv(args.accepted,(*KEYS,"order_date",*MEASURES))
    rejected=read_csv(args.rejected,("rejection_reason",))
    from dotenv import load_dotenv
    import mysql.connector
    load_dotenv()
    connection=mysql.connector.connect(host=os.getenv("MYSQL_HOST","localhost"),
       port=int(os.getenv("MYSQL_PORT","3306")),user=os.getenv("MYSQL_USER","root"),
       password=os.environ["MYSQL_PASSWORD"],database=os.getenv("MYSQL_DATABASE","NovaMart_ETL_DB"))
    try:
        connection.start_transaction(consistent_snapshot=True, isolation_level="REPEATABLE READ", readonly=True)
        cursor=connection.cursor(dictionary=True)
        try:
            failed=export_reports(cursor,args.run_id,source,accepted,rejected,args.output,
                                   loaded_includes_skipped=args.loaded_includes_skipped)
        finally:
            cursor.close()
        connection.rollback()
    finally:
        connection.close()
    print(f"Member 5 QA: {'FAIL' if failed else 'PASS'} ({failed} failed checks). Reports: {args.output}")
    return 1 if failed else 0


if __name__=="__main__":
    raise SystemExit(main())
