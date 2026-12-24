"""Executable synthetic fixture: not the team's live MySQL database."""
import csv
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from run_member5 import export_reports

def row(oid,quantity=2,price=100,discount=10):
    return dict(order_id=oid,order_date="2026-12-24",customer_id="C1",product_id="P1",
                store_id="S1",quantity=quantity,unit_price=price,discount=discount,
                gross_amount=quantity*price,net_sales=quantity*price-discount)

SCHEMA="""
CREATE TABLE customers(customer_id TEXT PRIMARY KEY,customer_name TEXT);
CREATE TABLE products(product_id TEXT PRIMARY KEY,product_name TEXT,category TEXT);
CREATE TABLE stores(store_id TEXT PRIMARY KEY,store_name TEXT,city TEXT,region TEXT);
CREATE TABLE sales(order_id TEXT PRIMARY KEY,order_date TEXT,customer_id TEXT,
product_id TEXT,store_id TEXT,quantity INTEGER,unit_price NUMERIC,discount NUMERIC,
gross_amount NUMERIC,net_sales NUMERIC,run_id TEXT);
CREATE TABLE rejected_records(run_id TEXT,rejection_reason TEXT);
CREATE TABLE etl_run_log(run_id TEXT PRIMARY KEY,status TEXT,source_row_count INTEGER,
valid_row_count INTEGER,rejected_row_count INTEGER,loaded_row_count INTEGER,
inserted_count INTEGER,updated_count INTEGER,skipped_duplicate_count INTEGER);
INSERT INTO customers VALUES ('C1','Test Customer');
INSERT INTO products VALUES ('P1','Test Product','Test Category');
INSERT INTO stores VALUES ('S1','Test Store','Test City','Test Region');
"""

class SQLiteCursor:
    """Adapt MySQL's run session variable for SQL-compatible fixture testing."""
    def __init__(self,conn):
        self.cur=conn.cursor()
        self.run_id=None
    def execute(self,sql,params=()):
        if sql=="SET @run_id = %s":
            self.run_id=params[0]
        elif "@run_id" in sql:
            self.cur.execute(sql.replace("@run_id",":run_id"),{"run_id":self.run_id})
        else:
            self.cur.execute(sql,params)
    def fetchall(self):
        return self.cur.fetchall()
    @property
    def description(self):
        return self.cur.description

def insert_sale(conn,r,run):
    columns=("order_id","order_date","customer_id","product_id","store_id","quantity",
             "unit_price","discount","gross_amount","net_sales")
    conn.execute("INSERT INTO sales VALUES (?,?,?,?,?,?,?,?,?,?,?)",tuple(r[c] for c in columns)+(run,))

def add_audit(conn,run,accepted,rejected,inserted,skipped):
    conn.execute("INSERT INTO etl_run_log VALUES (?,?,?,?,?,?,?,?,?)",
                 (run,"partial_success" if rejected else "success",accepted+rejected,
                  accepted,rejected,inserted,inserted,0,skipped))
    if rejected:
        conn.executemany("INSERT INTO rejected_records VALUES (?,?)",[(run,"invalid quantity")]*rejected)

def fixture():
    conn=sqlite3.connect(":memory:")
    conn.row_factory=sqlite3.Row
    conn.executescript(SCHEMA)
    accepted=[row("O1"),row("O2",3,50,0)]
    rejected=[dict(row("BAD"),quantity="three",rejection_reason="invalid quantity")]
    source=accepted+rejected
    for r in accepted:
        insert_sale(conn,r,"FIXTURE-B1")
    add_audit(conn,"FIXTURE-B1",2,1,2,0)
    return conn,source,accepted,rejected

def read_rows(path):
    with open(path,newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))

class Member5Tests(unittest.TestCase):
    def setUp(self):
        self.conn,self.source,self.accepted,self.rejected=fixture()
        self.tmp=tempfile.TemporaryDirectory()
        self.out=Path(self.tmp.name)
    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()
    def run_reports(self, run="FIXTURE-B1",source=None,accepted=None,rejected=None,suffix="run"):
        return export_reports(SQLiteCursor(self.conn),run,
            self.source if source is None else source,self.accepted if accepted is None else accepted,
            self.rejected if rejected is None else rejected,self.out/suffix,fixture=True)
    def test_baseline_and_all_ten_sql_queries(self):
        self.assertEqual(self.run_reports(),0)
        self.assertEqual(len(list((self.out/"run/sql_results").glob("Q*.csv"))),10)
        self.assertEqual(read_rows(self.out/"run/sql_results/Q01.csv")[0]["total_orders"],"2")
        self.assertEqual(float(read_rows(self.out/"run/sql_results/Q01.csv")[0]["total_net_sales"]),340.0)
    def test_repeated_delivery_skipped_existing(self):
        add_audit(self.conn,"FIXTURE-RERUN",2,1,0,2)
        self.assertEqual(self.run_reports("FIXTURE-RERUN"),0)
        self.assertEqual(read_rows(self.out/"run/sql_results/Q01.csv")[0]["total_orders"],"0")
    def test_incremental_new_and_existing(self):
        new=row("O3",1,200,20)
        insert_sale(self.conn,new,"FIXTURE-B2")
        add_audit(self.conn,"FIXTURE-B2",2,0,1,1)
        self.assertEqual(self.run_reports("FIXTURE-B2",[self.accepted[0],new],[self.accepted[0],new],[]),0)
        self.assertEqual(len(read_rows(self.out/"run/final_reporting_dataset.csv")),3)
    def test_inc07_tampered_total_then_restore(self):
        self.conn.execute("UPDATE sales SET net_sales=1 WHERE order_id='O1'")
        self.assertGreater(self.run_reports(suffix="tampered"),0)
        self.assertIn("warehouse gross/net mismatch",read_rows(self.out/"tampered/row_discrepancies.csv")[0]["issue"])
        self.conn.execute("UPDATE sales SET net_sales=190 WHERE order_id='O1'")
        self.assertEqual(self.run_reports(suffix="recovered"),0)
    def test_source_audit_count_mismatch(self):
        self.conn.execute("UPDATE etl_run_log SET source_row_count=99")
        self.assertGreater(self.run_reports(),0)
    def test_missing_warehouse_record(self):
        self.conn.execute("DELETE FROM sales WHERE order_id='O1'")
        self.assertGreater(self.run_reports(),0)
    def test_equal_total_but_wrong_individual_orders(self):
        self.conn.execute("UPDATE sales SET net_sales=net_sales+10 WHERE order_id='O1'")
        self.conn.execute("UPDATE sales SET net_sales=net_sales-10 WHERE order_id='O2'")
        self.assertGreater(self.run_reports(),0)
        self.assertEqual(len(read_rows(self.out/"run/row_discrepancies.csv")),2)
    def test_missing_rejection_reason(self):
        bad=[dict(self.rejected[0],rejection_reason="")]
        self.assertGreater(self.run_reports(rejected=bad),0)
    def test_no_audit_record(self):
        with self.assertRaises(ValueError):
            self.run_reports("NOT-FOUND")

def generate_evidence():
    out=ROOT/"reports/test_evidence"
    conn,source,accepted,rejected=fixture()
    def run(name,run_id,src=source,acc=accepted,rej=rejected):
        failures=export_reports(SQLiteCursor(conn),run_id,src,acc,rej,out/name,fixture=True)
        print(f"{name}: {'PASS' if failures==0 else 'FAIL (expected for injected incident)'}; failed checks={failures}")
        return failures
    assert run("baseline","FIXTURE-B1")==0
    add_audit(conn,"FIXTURE-RERUN",2,1,0,2)
    assert run("rerun","FIXTURE-RERUN")==0
    new=row("O3",1,200,20)
    insert_sale(conn,new,"FIXTURE-B2")
    add_audit(conn,"FIXTURE-B2",2,0,1,1)
    assert run("incremental","FIXTURE-B2",[accepted[0],new],[accepted[0],new],[])==0
    conn.execute("UPDATE sales SET net_sales=1 WHERE order_id='O1'")
    assert run("INC07_tampered","FIXTURE-B1")>0
    conn.execute("UPDATE sales SET net_sales=190 WHERE order_id='O1'")
    assert run("INC07_restored","FIXTURE-B1")==0
    conn.close()

if __name__=="__main__":
    if "--evidence" in sys.argv:
        generate_evidence()
    else:
        unittest.main()
