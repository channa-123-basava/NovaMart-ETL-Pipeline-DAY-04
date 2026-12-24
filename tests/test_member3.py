"""Offline contract tests with a simulated connection (not a substitute for MySQL)."""
import sys
import unittest
from pathlib import Path
from datetime import date
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from load import normalize_sale, normalize_master, load_data, money

SALE=dict(order_id="ORD-0001",order_date="2026-12-01",customer_id="CUS-001",
          product_id="PRD-003",store_id="STR-005",quantity=4,unit_price="1363.95",
          discount="272.79",gross_amount="5455.80",net_sales="5183.01")

class Cursor:
    def __init__(self,db): self.db=db; self.result=None
    def execute(self,q,params):
        if q.startswith("SELECT active_flag"): self.result=("Y",)
        elif q.startswith("SELECT order_id"): self.result=self.db.target.get(params[0])
        elif q.startswith("INSERT INTO sales ("): self.db.target[params[0]]=params[:10]
    def executemany(self,q,params): pass
    def fetchone(self): return self.result
    def close(self): pass

class FakeDB:
    def __init__(self): self.target={}; self.in_transaction=False; self.snapshot={}
    def cursor(self): return Cursor(self)
    def start_transaction(self): self.snapshot=self.target.copy(); self.in_transaction=True
    def commit(self): self.in_transaction=False
    def rollback(self): self.target=self.snapshot.copy(); self.in_transaction=False

class Tests(unittest.TestCase):
    def test_decimal(self):
        self.assertEqual(normalize_sale(SALE)[-1],Decimal("5183.01"))
    def test_invalid_money(self):
        for v in ("NaN","-1","1.001"):
            with self.assertRaises(ValueError): money(v)
    def test_quantity(self):
        for q in (0,"three",1.5,-2):
            with self.assertRaises(ValueError): normalize_sale(dict(SALE,quantity=q))
    def test_incorrect_derived(self):
        with self.assertRaises(ValueError): normalize_sale(dict(SALE,net_sales="0"))
    def test_missing_column(self):
        r=dict(SALE); del r["discount"]
        with self.assertRaises(ValueError): normalize_sale(r)
    def test_master_flag(self):
        r=dict(product_id="PRD-050",product_name="Example",category=" ELECTRONICS ",standard_price="5",active_flag=" n ")
        self.assertEqual(normalize_master("products",r)[-1],"N")
    def test_repeat_idempotence(self):
        db=FakeDB()
        self.assertEqual(load_data(db,[SALE],"run1")["inserted_count"],1)
        self.assertEqual(load_data(db,[SALE],"run2")["skipped_duplicate_count"],1)
        self.assertEqual(len(db.target),1)
    def test_conflict(self):
        db=FakeDB(); load_data(db,[SALE],"run1")
        with self.assertRaises(ValueError): load_data(db,[dict(SALE,order_date="2026-12-02")],"run2")
        self.assertEqual(db.target["ORD-0001"][1],date(2026,12,1))
    def test_failure_rollback(self):
        db=FakeDB()
        with self.assertRaises(RuntimeError): load_data(db,[SALE],"run1",fail_after=1)
        self.assertEqual(len(db.target),0)
        self.assertEqual(load_data(db,[SALE],"run2")["loaded_row_count"],1)
    def test_duplicate_batch(self):
        db=FakeDB()
        with self.assertRaises(ValueError): load_data(db,[SALE,SALE],"run1")
        self.assertFalse(db.target)

if __name__=="__main__": unittest.main(verbosity=2)
