"""Transactional Member 3 warehouse loader and independent command line entry point."""
from __future__ import annotations
import argparse
import csv
import json
import sys
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from uuid import uuid4

try:
    from .db_connection import connect_database, create_tables, ROOT
except ImportError:
    from db_connection import connect_database, create_tables, ROOT

MASTER = {
    "customers": ("customer_id","customer_name","email","city","registration_date"),
    "products": ("product_id","product_name","category","standard_price","active_flag"),
    "stores": ("store_id","store_name","city","region"),
}
SALE = ("order_id","order_date","customer_id","product_id","store_id","quantity",
        "unit_price","discount","gross_amount","net_sales")
STAGE = ("run_id",)+SALE+("source_file",)
REPORT = ("run_id","batch_name","valid_row_count","inserted_count","updated_count",
          "skipped_duplicate_count","loaded_row_count","rejected_row_count","status")

def rows(data):
    if hasattr(data,"to_dict"): return data.to_dict(orient="records")
    return list(data)

def read_csv(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames):
            raise ValueError(f"Invalid CSV header: {path}")
        result=list(reader)
        if any(None in r or any(v is None for v in r.values()) for r in result):
            raise ValueError(f"Malformed CSV rows: {path}")
        return result

def required(v, field, limit=255):
    if v is None: raise ValueError(f"Missing {field}")
    v=str(v).strip()
    if not v or v.lower() in {"nan","nat","<na>"} or len(v)>limit:
        raise ValueError(f"Invalid {field}")
    return v

def money(v,limit=Decimal("9999999999.99")):
    try:
        d=Decimal(str(v).strip())
        if not d.is_finite() or d<0 or d>limit or d!=d.quantize(Decimal(".01")):
            raise ValueError("Invalid money or excess precision")
        return d.quantize(Decimal(".01"))
    except InvalidOperation as exc: raise ValueError("Invalid money") from exc

def iso_date(v):
    if isinstance(v,datetime): return v.date()
    if isinstance(v,date): return v
    return date.fromisoformat(required(v,"date"))

def normalize_sale(r):
    missing=set(SALE)-set(r)
    if missing: raise ValueError(f"Transformed sales missing columns: {sorted(missing)}")
    try:
        q=Decimal(str(r["quantity"]))
        if not q.is_finite() or q<=0 or q!=q.to_integral_value() or q>2147483647:
            raise ValueError("quantity must be a positive integer")
    except InvalidOperation as exc: raise ValueError("Invalid quantity") from exc
    p,d=money(r["unit_price"]),money(r["discount"])
    g,n=(money(r[k],Decimal("999999999999.99")) for k in ("gross_amount","net_sales"))
    if p<=0 or g!=q*p or n!=g-d:
        raise ValueError("Invalid price, discount or calculated amount")
    return (required(r["order_id"],"order_id",40),iso_date(r["order_date"]),
            *(required(r[k],k,32) for k in ("customer_id","product_id","store_id")),
            int(q),p,d,g,n)

def normalize_master(table,r):
    result=[]
    for k in MASTER[table]:
        if k=="standard_price":
            val=money(r[k])
            if val<=0: raise ValueError("standard_price must be positive")
        elif k=="registration_date": val=iso_date(r[k])
        else:
            limits={"customer_id":32,"product_id":32,"store_id":32,"customer_name":150,
                    "email":255,"city":100,"category":100,"region":100,
                    "store_name":200,"product_name":200,"active_flag":1}
            val=required(r[k],k,limits[k])
            if k in ("city","category","region"): val=val.title()
            if k=="email": val=val.lower()
            if k=="active_flag":
                val=val.upper()
                if val not in ("Y","N"): raise ValueError("active_flag must be Y/N")
        result.append(val)
    return tuple(result)

def load_masters(connection, customers, products, stores):
    """Insert new dimensions or update changed attributes; never delete/truncate."""
    prepared={}
    for table,data in zip(MASTER,(customers,products,stores)):
        records=[normalize_master(table,r) for r in rows(data)]
        if not records or len({r[0] for r in records})!=len(records):
            raise ValueError(f"{table}: empty master or duplicate primary key")
        prepared[table]=records
    cur=connection.cursor()
    try:
        for table,records in prepared.items():
            fields=MASTER[table]
            query=f"INSERT INTO {table} ({','.join(fields)}) VALUES ({','.join(['%s']*len(fields))})"
            query+=" ON DUPLICATE KEY UPDATE "+",".join(f"{f}=VALUES({f})" for f in fields[1:])
            cur.executemany(query,records)
        connection.commit()
        return {table:len(v) for table,v in prepared.items()}
    except Exception:
        connection.rollback()
        raise
    finally: cur.close()

def load_data(connection, transformed_df, run_id, *, source_file="sales_orders.csv",
              rejected_df=None, fail_after=None):
    """Load atomically. Identical existing sales are skipped; conflicting IDs fail.
    Returns committed counts, loaded_row_count = inserted + updated (skips excluded).
    Caller owns audit run logging. Pass a fresh dedicated connection with no pending work.
    """
    run_id=required(run_id,"run_id",64)
    prepared=[(normalize_sale(r),required(r.get("source_file",source_file),"source_file"))
              for r in rows(transformed_df)]
    if len({r[0][0] for r in prepared})!=len(prepared):
        raise ValueError("Duplicate order_id in transformed batch")
    rejected=rows(rejected_df) if rejected_df is not None else []
    # Preserve source row numbers when available; otherwise reject-file physical
    # row number is explicitly identified as such in the JSON evidence.
    prepared_rejects=[]
    for i,r in enumerate(rejected,2):
        raw=dict(r)
        reason=required(r.get("rejection_reason"),"rejection_reason",10000)
        src=required(r.get("source_file",source_file),"source_file")
        raw_num=r.get("source_row_number")
        num=int(raw_num) if raw_num not in (None,"") else i
        if num<1: raise ValueError("Invalid rejection row number")
        if raw_num in (None,""): raw["_row_number_basis"]="rejected CSV row (header=1)"
        key=str(r.get("order_id","")).strip() or None
        prepared_rejects.append((run_id,src,num,key,reason,json.dumps(raw,default=str)))
    counts={"valid_row_count":len(prepared),"inserted_count":0,"updated_count":0,
            "skipped_duplicate_count":0,"loaded_row_count":0,"rejected_row_count":len(rejected)}
    if connection.in_transaction: raise RuntimeError("Commit pending work before load_data")
    cur=connection.cursor()
    try:
        connection.start_transaction()
        cur.execute("DELETE FROM sales_staging WHERE run_id=%s",(run_id,))
        if prepared:
            cur.executemany("INSERT INTO sales_staging ("+",".join(STAGE)+") VALUES ("+
                            ",".join(["%s"]*len(STAGE))+")",[(run_id,)+sale+(src,) for sale,src in prepared])
        for sale,src in prepared:
            cur.execute("SELECT active_flag FROM products WHERE product_id=%s FOR SHARE",(sale[3],))
            product=cur.fetchone()
            if not product or product[0]!="Y": raise ValueError(f"Unknown/inactive product: {sale[3]}")
            cur.execute("SELECT "+",".join(SALE)+" FROM sales WHERE order_id=%s FOR UPDATE",(sale[0],))
            prior=cur.fetchone()
            if prior:
                if tuple(prior)!=sale: raise ValueError(f"Conflicting existing order_id: {sale[0]}")
                counts["skipped_duplicate_count"]+=1
                continue
            cur.execute("INSERT INTO sales ("+",".join(SALE)+",run_id,source_file) VALUES ("+
                        ",".join(["%s"]*(len(SALE)+2))+")",sale+(run_id,src))
            counts["inserted_count"]+=1
            if fail_after is not None and counts["inserted_count"]>=fail_after:
                raise RuntimeError("Controlled test failure before commit")
        if prepared_rejects:
            cur.executemany("INSERT INTO rejected_records (run_id,source_file,source_row_number,order_id,rejection_reason,raw_record) VALUES (%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE rejection_reason=VALUES(rejection_reason),raw_record=VALUES(raw_record)",prepared_rejects)
        counts["loaded_row_count"]=counts["inserted_count"]
        assert counts["valid_row_count"]==counts["inserted_count"]+counts["skipped_duplicate_count"]
        connection.commit()
        return counts
    except Exception:
        connection.rollback()
        raise
    finally: cur.close()

def append_report(path,row):
    path.parent.mkdir(parents=True,exist_ok=True)
    exists=path.exists() and path.stat().st_size>0
    with path.open("a",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=REPORT)
        if not exists: writer.writeheader()
        writer.writerow({k:row[k] for k in REPORT})

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--schema-only",action="store_true")
    p.add_argument("--masters-only",action="store_true")
    p.add_argument("--valid",type=Path,default=ROOT/"data/processed/valid_sales.csv")
    p.add_argument("--rejected",type=Path,default=ROOT/"data/processed/rejected_sales.csv")
    p.add_argument("--batch-name",default="novamart_day04_batch1")
    p.add_argument("--source-file",default="sales_orders.csv")
    p.add_argument("--fail-after",type=int)
    args=p.parse_args()
    conn=None
    try:
        if not (args.schema_only or args.masters_only):
            sales=read_csv(args.valid); rejected=read_csv(args.rejected)
            if not sales and not rejected: raise ValueError("Empty accepted and rejected outputs")
            if args.fail_after is not None and args.fail_after<1: raise ValueError("--fail-after must be positive")
        conn=connect_database(database=False)
        create_tables(conn)
        print("Database schema ready: NovaMart_ETL_DB")
        if args.schema_only: return 0
        masters=load_masters(conn,*(read_csv(ROOT/"data/raw"/(t+".csv")) for t in MASTER))
        print("Masters:",json.dumps(masters))
        if args.masters_only: return 0
        run_id=str(uuid4())
        start=datetime.now(timezone.utc).replace(tzinfo=None)
        cur=conn.cursor()
        cur.execute("INSERT INTO etl_run_log(run_id,batch_name,start_time,status,source_row_count,valid_row_count,rejected_row_count) VALUES (%s,%s,%s,'running',%s,%s,%s)",(run_id,args.batch_name,start,len(sales)+len(rejected),len(sales),len(rejected)))
        conn.commit()
        # Run audit remains outside the transaction so a rollback does not erase it.
        try:
            counts=load_data(conn,sales,run_id,source_file=args.source_file,rejected_df=rejected,fail_after=args.fail_after)
            status="partial_success" if rejected else "success"
            error=None
        except Exception as exc:
            counts={"valid_row_count":len(sales),"inserted_count":0,"updated_count":0,"skipped_duplicate_count":0,"loaded_row_count":0,"rejected_row_count":len(rejected)}
            status="failed"; error=str(exc)
        end=datetime.now(timezone.utc).replace(tzinfo=None)
        cur.execute("UPDATE etl_run_log SET end_time=%s,duration_seconds=%s,status=%s,loaded_row_count=%s,inserted_count=%s,updated_count=%s,skipped_duplicate_count=%s,error_details=%s WHERE run_id=%s",(end,(end-start).total_seconds(),status,counts["loaded_row_count"],counts["inserted_count"],counts["updated_count"],counts["skipped_duplicate_count"],error,run_id))
        conn.commit(); cur.close()
        result=dict(run_id=run_id,batch_name=args.batch_name,status=status,**counts)
        append_report(ROOT/"reports/database_load_report.csv",result)
        print(json.dumps(result,indent=2))
        if error: print("Load failed:",error,file=sys.stderr); return 1
        return 0
    except Exception as exc:
        print("Member 3 loader:",str(exc),file=sys.stderr); return 1
    finally:
        if conn is not None: conn.close()

if __name__=="__main__": sys.exit(main())
