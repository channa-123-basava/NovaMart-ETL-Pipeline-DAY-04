"""Run Member 5's reports against the actual committed CSVs in isolated SQLite.
Does not run the team MySQL server or Member 3 loader. No source CSVs are edited.
"""
import argparse
import csv
import sqlite3
import sys
from pathlib import Path
from decimal import Decimal

from run_member5 import read_csv, export_reports, money, write_csv

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"tests"))
from test_member5 import SCHEMA, SQLiteCursor, insert_sale

def records(df):
    return df.to_dict(orient="records")

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--team-root",type=Path,default=ROOT.parent)
    arg.add_argument("--output",type=Path,required=True)
    args=arg.parse_args()
    team=args.team_root.resolve()
    out=args.output.resolve()
    if out.exists() and any(out.iterdir()):
        arg.error("Select a fresh output directory.")
    sys.path.insert(0,str(team))
    import pandas as pd
    from src.validate import validate_data
    from src.transform import transform_data
    raw=team/"data/raw"
    source=read_csv(raw/"sales_orders.csv")
    accepted=read_csv(team/"data/processed/valid_sales.csv")
    rejected=read_csv(team/"data/processed/rejected_sales.csv")
    source2=read_csv(team/"data/batch2/sales_orders_batch2.csv")
    masters=[pd.read_csv(raw/f"{t}.csv",dtype=str) for t in ("customers","products","stores")]
    valid2,reject2=validate_data(pd.DataFrame(source2),*masters)
    accepted2=records(transform_data(valid2,*masters))
    for r in accepted2:
        r["order_date"]=r["order_date"].date().isoformat()
    rejected2=records(reject2)
    conn=sqlite3.connect(":memory:")
    conn.row_factory=sqlite3.Row
    conn.executescript(SCHEMA)
    for t in ("customers","products","stores"):
        conn.execute(f"DELETE FROM {t}")
    for table,cols in (
        ("customers",("customer_id","customer_name")),
        ("products",("product_id","product_name","category")),
        ("stores",("store_id","store_name","city","region")),
    ):
        for row in read_csv(raw/f"{table}.csv"):
            vals=[row[c].strip().title() if c in ("category","city","region") else row[c].strip() for c in cols]
            conn.execute(f"INSERT INTO {table} VALUES ({','.join('?' for _ in cols)})",vals)
    summary=[]
    def run(name,sales,valid,invalid,expected_insert,expected_skip,expected_total):
        # Simulate the documented skip-identical policy; no MySQL transaction claim.
        inserted=skipped=0
        for row in valid:
            prior=conn.execute("SELECT * FROM sales WHERE order_id=?",(row["order_id"],)).fetchone()
            if prior is None:
                insert_sale(conn,row,name)
                inserted+=1
            else:
                for k in ("order_date","customer_id","product_id","store_id"):
                    assert str(prior[k])==str(row[k]), (name,k,row["order_id"])
                for k in ("quantity","unit_price","discount","gross_amount","net_sales"):
                    assert money(prior[k])==money(row[k]), (name,k,row["order_id"])
                skipped+=1
        status="partial_success" if invalid else "success"
        conn.execute("INSERT INTO etl_run_log VALUES (?,?,?,?,?,?,?,?,?)",
            (name,status,len(sales),len(valid),len(invalid),inserted,inserted,0,skipped))
        conn.executemany("INSERT INTO rejected_records VALUES (?,?)",
            [(name,r["rejection_reason"]) for r in invalid])
        failures=export_reports(SQLiteCursor(conn),name,sales,valid,invalid,out/name,
            fixture="SQLite reference warehouse using committed team CSVs")
        total_orders=conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
        total_net=sum((money(r[0]) for r in conn.execute("SELECT net_sales FROM sales")),Decimal("0.00"))
        assert (inserted,skipped,total_orders)==(expected_insert,expected_skip,expected_total)
        assert failures==0
        summary.append(dict(run=name,source=len(sales),valid=len(valid),rejected=len(invalid),inserted=inserted,
            skipped=skipped,warehouse_orders=total_orders,warehouse_net_sales=total_net,qa="PASS"))
        print(name,summary[-1])
    run("REFERENCE-B1",source,accepted,rejected,38,0,38)
    run("REFERENCE-RERUN",source,accepted,rejected,0,38,38)
    run("REFERENCE-B2",source2,accepted2,rejected2,10,10,48)
    assert summary[0]["warehouse_net_sales"]==Decimal("161005.64")
    assert summary[-1]["warehouse_net_sales"]==Decimal("194820.89")
    # INC-07: one intentional incorrect net amount in this disposable reference copy only.
    original=conn.execute("SELECT net_sales FROM sales WHERE order_id='ORD-0001'").fetchone()[0]
    conn.execute("UPDATE sales SET net_sales=net_sales+1 WHERE order_id='ORD-0001'")
    failures=export_reports(SQLiteCursor(conn),"REFERENCE-B1",source,accepted,rejected,out/"INC07_tampered",
        fixture="SQLite reference warehouse using committed team CSVs")
    assert failures>0
    conn.execute("UPDATE sales SET net_sales=? WHERE order_id='ORD-0001'",(original,))
    assert export_reports(SQLiteCursor(conn),"REFERENCE-B1",source,accepted,rejected,out/"INC07_restored",
        fixture="SQLite reference warehouse using committed team CSVs")==0
    print("INC-07 detected:",failures,"failed checks; recovery PASS")
    write_csv(out/"baseline_summary.csv",list(summary[0]),summary)
    conn.close()

if __name__=="__main__":
    main()
