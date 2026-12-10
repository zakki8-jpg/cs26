"""Service / database tests. Run:  python -m unittest discover -s tests -v"""
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import DatabaseManager                      # noqa: E402
from app.core.errors import (BusinessRuleError, DuplicateError,    # noqa: E402
                             InsufficientStockError, NotFoundError, ValidationError)
from app.services import ServiceHub                                # noqa: E402

TODAY = date.today()


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "test.db")
        self.db = DatabaseManager(self.path)
        self.s = ServiceHub(self.db)
        self.cat = self.s.categories.list_all()[0]["category_id"]
        self.sup = self.s.suppliers.create("CleanPro", "0917 123 4567", "a@b.ph", "Davao")

    def tearDown(self):
        self.db.close()
        self.dir.cleanup()

    def item(self, name="Detergent", qty=10, reorder=5, cost=100):
        return self.s.inventory.create(name, self.cat, "bottle", qty, reorder, cost)

    def qty(self, item_id):
        return self.db.fetch_value("SELECT quantity FROM inventory WHERE item_id=?", (item_id,))

    def count(self, table):
        return self.db.fetch_value(f"SELECT COUNT(*) FROM {table}")


class TestDatabase(Base):
    def test_database_file_and_nine_tables_created(self):
        self.assertTrue(os.path.exists(self.path))
        names = {r[0] for r in self.db.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")}
        expected = {"users", "categories", "inventory", "suppliers", "purchases", "purchase_details",
                    "stock_issues", "stock_issue_details", "transactions"}
        self.assertTrue(expected.issubset(names))

    def test_foreign_keys_enforced(self):
        self.assertTrue(self.db.foreign_keys_enabled)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO inventory(category_id,item_name,unit) VALUES(999,'X','pcs')")

    def test_negative_quantity_blocked_by_database(self):
        i = self.item()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE inventory SET quantity=-1 WHERE item_id=?", (i,))

    def test_default_categories_seeded_once(self):
        n = len(self.s.categories.list_all())
        self.s.categories.delete(self.cat)           # delete a default category
        self.db.close()
        db2 = DatabaseManager(self.path)             # reopen: must NOT be re-created
        self.assertEqual(len(ServiceHub(db2).categories.list_all()), n - 1)
        db2.close()
        self.db = DatabaseManager(self.path)

    def test_legacy_database_is_preserved(self):
        """A database made by the original CleanStock_App.py opens with all records intact."""
        legacy = os.path.join(self.dir.name, "legacy.db")
        con = sqlite3.connect(legacy)
        con.executescript("""
        CREATE TABLE users(user_id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, full_name TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'Staff');
        CREATE TABLE categories(category_id INTEGER PRIMARY KEY AUTOINCREMENT, category_name TEXT NOT NULL UNIQUE, description TEXT);
        CREATE TABLE suppliers(supplier_id INTEGER PRIMARY KEY AUTOINCREMENT, supplier_name TEXT NOT NULL, contact_number TEXT, email TEXT, address TEXT);
        CREATE TABLE inventory(item_id INTEGER PRIMARY KEY AUTOINCREMENT, category_id INTEGER NOT NULL, item_name TEXT NOT NULL UNIQUE,
            quantity INTEGER NOT NULL DEFAULT 0 CHECK(quantity>=0), unit TEXT NOT NULL, reorder_level INTEGER NOT NULL DEFAULT 5 CHECK(reorder_level>=0),
            unit_cost REAL NOT NULL DEFAULT 0 CHECK(unit_cost>=0), FOREIGN KEY(category_id) REFERENCES categories(category_id));
        INSERT INTO users(username,full_name,role) VALUES('admin','System Administrator','Administrator');
        INSERT INTO categories(category_name,description) VALUES('Old Cat','kept');
        INSERT INTO suppliers(supplier_name) VALUES('Old Supplier');
        INSERT INTO inventory(category_id,item_name,quantity,unit,reorder_level,unit_cost) VALUES(1,'Old Item',7,'pcs',5,10);
        """)
        con.commit(); con.close()
        db = DatabaseManager(legacy)
        s = ServiceHub(db)
        self.assertEqual([r["item_name"] for r in s.inventory.list_all()], ["Old Item"])
        self.assertEqual(s.inventory.list_all()[0]["quantity"], 7)
        self.assertEqual([r["supplier_name"] for r in s.suppliers.list_all()], ["Old Supplier"])
        self.assertEqual(len(s.categories.list_all()), 6)        # 'Old Cat' + 5 seeded defaults
        s.stock.record_stock_in(1, 1, 3, 12, TODAY)               # missing tables were added, so this works
        self.assertEqual(s.inventory.get(1)["quantity"], 10)
        db.close()


class TestScenario1to3Inventory(Base):
    def test_1_add_inventory_item(self):
        i = self.item("Bleach", 12, 4, 55.5)
        row = self.s.inventory.get(i)
        self.assertEqual((row["item_name"], row["quantity"], row["reorder_level"], row["unit_cost"]),
                         ("Bleach", 12, 4, 55.5))
        # opening stock must be explained in the history
        self.assertEqual(self.db.fetch_value("SELECT COUNT(*) FROM transactions WHERE item_id=? AND transaction_type='ADJUSTMENT'", (i,)), 1)

    def test_2_update_inventory_item(self):
        i = self.item("Bleach", 12)
        other = self.s.categories.create("Test Cat")
        self.s.inventory.update(i, "Bleach XL", other, "gallon", 9, 70)
        row = self.s.inventory.get(i)
        self.assertEqual((row["item_name"], row["category_id"], row["unit"], row["reorder_level"], row["unit_cost"]),
                         ("Bleach XL", other, "gallon", 9, 70.0))
        self.assertEqual(row["quantity"], 12)                       # quantity untouched by an edit

    def test_3_delete_unused_item(self):
        i = self.item("Temp", 5)
        self.s.inventory.delete(i)
        self.assertEqual(self.count("inventory"), 0)
        self.assertEqual(self.count("transactions"), 0)             # its opening-balance row went with it

    def test_3b_cannot_delete_item_with_history(self):
        i = self.item()
        self.s.stock.record_stock_in(self.sup, i, 1, 100, TODAY)
        with self.assertRaises(BusinessRuleError):
            self.s.inventory.delete(i)
        self.assertEqual(self.count("inventory"), 1)

    def test_search(self):
        self.item("Liquid Detergent"); self.item("Bleach")
        self.assertEqual([r["item_name"] for r in self.s.inventory.list_all("deter")], ["Liquid Detergent"])
        self.assertEqual(len(self.s.inventory.list_all("")), 2)
        self.assertEqual(self.s.inventory.list_all("zzz"), [])

    def test_duplicate_item_name_case_insensitive(self):
        self.item("Bleach")
        with self.assertRaises(DuplicateError):
            self.item("  bLeAcH ")


class TestScenario4StockIn(Base):
    def test_4_valid_stock_in_updates_everything(self):
        i = self.item(qty=10, cost=100)
        r = self.s.stock.record_stock_in(self.sup, i, 5, 120.5, TODAY, "weekly")
        self.assertEqual((r.new_quantity, r.total_amount), (15, 602.5))
        self.assertEqual(self.qty(i), 15)
        self.assertEqual(self.count("purchases"), 1)
        self.assertEqual(self.count("purchase_details"), 1)
        t = self.db.fetch_one("SELECT * FROM transactions WHERE transaction_type='STOCK IN'")
        self.assertEqual((t["item_id"], t["quantity"], t["source_type"], t["source_id"], t["remarks"]),
                         (i, 5, "PURCHASE", r.reference_id, "weekly"))
        d = self.db.fetch_one("SELECT * FROM purchase_details")
        self.assertEqual((d["quantity"], d["unit_cost"], d["subtotal"]), (5, 120.5, 602.5))
        self.assertEqual(self.s.inventory.get(i)["unit_cost"], 120.5)

    def test_rollback_when_a_step_fails(self):
        """If the last step fails, purchase/detail/inventory changes must all be undone."""
        i = self.item(qty=10)
        with mock.patch.object(type(self.s.stock), "_log_transaction", side_effect=sqlite3.OperationalError("boom")):
            with self.assertRaises(sqlite3.OperationalError):
                self.s.stock.record_stock_in(self.sup, i, 5, 100, TODAY)
        self.assertEqual(self.qty(i), 10)
        self.assertEqual(self.count("purchases"), 0)
        self.assertEqual(self.count("purchase_details"), 0)
        self.assertEqual(self.db.fetch_value("SELECT COUNT(*) FROM transactions WHERE transaction_type='STOCK IN'"), 0)

    def test_stock_in_unknown_supplier_rolls_back(self):
        i = self.item(qty=10)
        with self.assertRaises(NotFoundError):
            self.s.stock.record_stock_in(9999, i, 5, 100, TODAY)
        self.assertEqual((self.qty(i), self.count("purchases")), (10, 0))


class TestScenario5and6StockOut(Base):
    def test_5_valid_stock_out(self):
        i = self.item(qty=10)
        r = self.s.stock.record_stock_out(i, 4, "Washing", TODAY, "busy day")
        self.assertEqual(r.new_quantity, 6)
        self.assertEqual(self.qty(i), 6)
        self.assertEqual(self.count("stock_issues"), 1)
        self.assertEqual(self.count("stock_issue_details"), 1)
        t = self.db.fetch_one("SELECT * FROM transactions WHERE transaction_type='STOCK OUT'")
        self.assertEqual((t["quantity"], t["source_type"], t["remarks"]), (4, "STOCK ISSUE", "Washing - busy day"))

    def test_stock_out_exact_remaining_allowed_then_zero(self):
        i = self.item(qty=3)
        self.s.stock.record_stock_out(i, 3, "Use", TODAY)
        self.assertEqual(self.qty(i), 0)

    def test_6_stock_out_more_than_available_is_refused(self):
        i = self.item(qty=10)
        with self.assertRaises(InsufficientStockError) as ctx:
            self.s.stock.record_stock_out(i, 11, "Washing", TODAY)
        self.assertIn("Available: 10", str(ctx.exception))
        self.assertEqual(self.qty(i), 10)
        self.assertEqual((self.count("stock_issues"), self.count("stock_issue_details")), (0, 0))
        self.assertEqual(self.db.fetch_value("SELECT COUNT(*) FROM transactions WHERE transaction_type='STOCK OUT'"), 0)

    def test_stock_out_rollback_when_step_fails(self):
        i = self.item(qty=10)
        with mock.patch.object(type(self.s.stock), "_log_transaction", side_effect=sqlite3.OperationalError("boom")):
            with self.assertRaises(sqlite3.OperationalError):
                self.s.stock.record_stock_out(i, 4, "Washing", TODAY)
        self.assertEqual(self.qty(i), 10)
        self.assertEqual((self.count("stock_issues"), self.count("stock_issue_details")), (0, 0))


class TestScenario7Validation(Base):
    def test_7_empty_and_invalid_inventory_input(self):
        bad = [
            dict(name="", category_id=self.cat, unit="pcs", quantity=1, reorder_level=1, unit_cost=1),
            dict(name="   ", category_id=self.cat, unit="pcs", quantity=1, reorder_level=1, unit_cost=1),
            dict(name="A", category_id=self.cat, unit="", quantity=1, reorder_level=1, unit_cost=1),
            dict(name="A", category_id=None, unit="pcs", quantity=1, reorder_level=1, unit_cost=1),
            dict(name="A", category_id=self.cat, unit="pcs", quantity=-1, reorder_level=1, unit_cost=1),
            dict(name="A", category_id=self.cat, unit="pcs", quantity="abc", reorder_level=1, unit_cost=1),
            dict(name="A", category_id=self.cat, unit="pcs", quantity=1.5, reorder_level=1, unit_cost=1),
            dict(name="A", category_id=self.cat, unit="pcs", quantity=1, reorder_level=-2, unit_cost=1),
            dict(name="A", category_id=self.cat, unit="pcs", quantity=1, reorder_level=1, unit_cost=-5),
            dict(name="A", category_id=self.cat, unit="pcs", quantity=1, reorder_level=1, unit_cost="abc"),
            dict(name="A", category_id=self.cat, unit="pcs", quantity=1, reorder_level=1, unit_cost="nan"),
            dict(name="A", category_id=self.cat, unit="pcs", quantity=10**30, reorder_level=1, unit_cost=1),
            dict(name="A" * 101, category_id=self.cat, unit="pcs", quantity=1, reorder_level=1, unit_cost=1),
        ]
        for kwargs in bad:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValidationError):
                    self.s.inventory.create(**kwargs)
        self.assertEqual(self.count("inventory"), 0)

    def test_huge_number_gives_friendly_error_not_overflow(self):
        i = self.item()
        with self.assertRaises(ValidationError):
            self.s.stock.record_stock_in(self.sup, i, 99999999999999999999, 10, TODAY)

    def test_stock_in_invalid_input(self):
        i = self.item()
        cases = [dict(quantity=0), dict(quantity=-3), dict(quantity="x"), dict(unit_cost=0), dict(unit_cost=-1),
                 dict(unit_cost=""), dict(date=TODAY + timedelta(days=1)), dict(date="not a date"), dict(date=""),
                 dict(remarks="r" * 300)]
        base = dict(supplier_id=self.sup, item_id=i, quantity=1, unit_cost=10, date=TODAY, remarks="")
        for override in cases:
            with self.subTest(override=override):
                with self.assertRaises(ValidationError):
                    self.s.stock.record_stock_in(**{**base, **override})
        with self.assertRaises(NotFoundError):
            self.s.stock.record_stock_in(None, i, 1, 10, TODAY)
        with self.assertRaises(NotFoundError):
            self.s.stock.record_stock_in(self.sup, None, 1, 10, TODAY)
        self.assertEqual((self.count("purchases"), self.qty(i)), (0, 10))

    def test_stock_out_invalid_input(self):
        i = self.item()
        for override in (dict(quantity=0), dict(quantity=-1), dict(purpose=""), dict(purpose="   "),
                         dict(date=TODAY + timedelta(days=2))):
            with self.subTest(override=override):
                base = dict(item_id=i, quantity=1, purpose="Use", date=TODAY, remarks="")
                with self.assertRaises(ValidationError):
                    self.s.stock.record_stock_out(**{**base, **override})
        self.assertEqual((self.count("stock_issues"), self.qty(i)), (0, 10))

    def test_sql_injection_text_is_stored_literally(self):
        nasty = "x'); DROP TABLE inventory;--"
        i = self.s.inventory.create(nasty, self.cat, "pcs", 1, 1, 1)
        self.assertEqual(self.s.inventory.get(i)["item_name"], nasty)
        self.assertEqual(self.count("inventory"), 1)

    def test_category_rules(self):
        self.s.categories.create("Soaps")
        with self.assertRaises(DuplicateError):
            self.s.categories.create("soaps")
        with self.assertRaises(ValidationError):
            self.s.categories.create("  ")
        cid = self.s.categories.create("Temp")
        self.s.categories.update(cid, "Temp2", "d")
        with self.assertRaises(DuplicateError):
            self.s.categories.update(cid, "SOAPS")
        self.s.categories.update(cid, "temp2", "same name different case is allowed for itself")
        self.s.categories.delete(cid)
        self.item()                                                  # now use self.cat
        with self.assertRaises(BusinessRuleError):
            self.s.categories.delete(self.cat)

    def test_supplier_rules(self):
        for bad in (dict(name=""), dict(name="X", email="not-an-email"), dict(name="X", contact="abc"),
                    dict(name="X", contact="12")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValidationError):
                    self.s.suppliers.create(**bad)
        with self.assertRaises(DuplicateError):
            self.s.suppliers.create("cleanpro")
        sid = self.s.suppliers.create("Temp Supplier")
        self.s.suppliers.update(sid, "Temp Supplier 2", "0922 555 0148", "t@x.ph", "Tagum")
        self.s.suppliers.delete(sid)
        i = self.item()
        self.s.stock.record_stock_in(self.sup, i, 1, 10, TODAY)
        with self.assertRaises(BusinessRuleError):
            self.s.suppliers.delete(self.sup)


class TestDashboardAndHistory(Base):
    def test_dashboard_numbers_come_from_database(self):
        a = self.item("A", 10, 5)
        b = self.item("B", 3, 5)                                   # low stock
        self.s.stock.record_stock_in(self.sup, a, 5, 10, TODAY)
        self.s.stock.record_stock_out(a, 2, "Use", TODAY)
        st = self.s.dashboard.stats()
        self.assertEqual(st, {"total_items": 2, "total_quantity": 13 + 3, "low_stock": 1, "total_suppliers": 1,
                              "stock_in_count": 1, "stock_out_count": 1})
        low = self.s.dashboard.list_all()
        self.assertEqual([(r["item_name"], r["quantity"], r["unit"], r["reorder_level"]) for r in low],
                         [("B", 3, "bottle", 5)])

    def test_history_filters(self):
        a = self.item("A", 10)
        self.s.stock.record_stock_in(self.sup, a, 5, 10, TODAY)
        self.s.stock.record_stock_out(a, 2, "Use", TODAY)
        t = self.s.transactions
        self.assertEqual(len(t.list_all(None)), 3)                  # opening + in + out
        self.assertEqual([r["transaction_type"] for r in t.list_all("STOCK IN")], ["STOCK IN"])
        self.assertEqual([r["transaction_type"] for r in t.list_all("STOCK OUT")], ["STOCK OUT"])
        self.assertEqual(len(t.list_all(None, "use")), 1)


class TestScenario8Persistence(unittest.TestCase):
    def test_8_data_survives_closing_and_reopening(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "persist.db")
            db = DatabaseManager(path); s = ServiceHub(db)
            sup = s.suppliers.create("Persist Supplier")
            item = s.inventory.create("Persist Item", 1, "pcs", 10, 2, 5)
            s.stock.record_stock_in(sup, item, 5, 6, TODAY)
            s.stock.record_stock_out(item, 3, "Use", TODAY)
            db.close()
            del db, s
            db2 = DatabaseManager(path); s2 = ServiceHub(db2)
            self.assertEqual(s2.inventory.get(item)["quantity"], 12)
            self.assertEqual([r["supplier_name"] for r in s2.suppliers.list_all()], ["Persist Supplier"])
            self.assertEqual(len(s2.transactions.list_all()), 3)
            db2.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
