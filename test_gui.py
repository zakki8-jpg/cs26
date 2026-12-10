"""GUI tests: drive the real pages/buttons headlessly (QT_QPA_PLATFORM=offscreen).

Message boxes would block a test, so a RecordingNotifier replaces the real one;
it records every message the user *would* have seen.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PyQt6.QtWidgets import QApplication, QLabel            # noqa: E402

from app.ui.main_window import MainWindow                   # noqa: E402
from app.ui.theme import apply_theme                        # noqa: E402

app = QApplication.instance() or QApplication([])
apply_theme(app)

DASH, INV, CAT, SUP, IN, OUT, HIST = range(7)


class RecordingNotifier:
    def __init__(self):
        self.messages = []        # (kind, title, text)
        self.confirm_answer = True

    def success(self, m): self.messages.append(("success", "", m))
    def info(self, t, m): self.messages.append(("info", t, m))
    def warning(self, t, m): self.messages.append(("warning", t, m))
    def error(self, t, m): self.messages.append(("error", t, m))

    def confirm(self, t, m, yes_text="Yes"):
        self.messages.append(("confirm", t, m))
        return self.confirm_answer

    def last(self): return self.messages[-1]
    def kinds(self): return [m[0] for m in self.messages]


def open_window(path):
    w = MainWindow(path)
    n = RecordingNotifier()
    for page in w.pages:
        page.notify = n
    w.show()
    return w, n


class GuiBase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "gui.db")
        self.w, self.n = open_window(self.path)
        self.inv, self.cat, self.sup = self.w.pages[INV], self.w.pages[CAT], self.w.pages[SUP]
        self.sin, self.sout, self.hist, self.dash = self.w.pages[IN], self.w.pages[OUT], self.w.pages[HIST], self.w.pages[DASH]

    def tearDown(self):
        self.w.close()
        self.dir.cleanup()

    # helpers -----------------------------------------------------------------
    def add_supplier(self, name="CleanPro Trading"):
        self.w.navigate(SUP)
        self.sup.name.setText(name)
        self.sup.add_button.click()

    def add_item(self, name="Liquid Detergent", qty=10, reorder=5, cost=100.0, unit="bottle"):
        self.w.navigate(INV)
        p = self.inv
        p.name.setText(name)
        p.category.setCurrentIndex(0)
        p.unit.setCurrentText(unit)
        p.quantity.setValue(qty); p.reorder.setValue(reorder); p.cost.setValue(cost)
        p.add_button.click()

    def select_row_with(self, table, column, text):
        for r in range(table.rowCount()):
            if table.item(r, column).text() == text:
                table.selectRow(r)
                return
        self.fail(f"row {text!r} not in table")

    def names(self, table, col=1):
        return [table.item(r, col).text() for r in range(table.rowCount())]

    def stat(self, key):
        return self.dash.cards[key].value_label.text()


class TestNavigationAndTheme(GuiBase):
    def test_sidebar_navigation_switches_pages_and_header(self):
        for i, page in enumerate(self.w.pages):
            self.w.sidebar.buttons[i].click()
            self.assertEqual(self.w.stack.currentIndex(), i)
            self.assertEqual(self.w.title_label.text(), page.page_title)
        self.assertEqual(len(self.w.pages), 7)

    def test_theme_is_light_with_dark_text(self):
        pal = app.palette()
        from PyQt6.QtGui import QPalette
        window, text = pal.color(QPalette.ColorRole.Window), pal.color(QPalette.ColorRole.WindowText)
        self.assertGreater(window.lightness(), 200)       # light background
        self.assertLess(text.lightness(), 90)             # dark text


class TestInventoryGui(GuiBase):
    def test_1_add_item_via_form(self):
        self.add_item("Bleach 1L", 12, 4, 55.5)
        self.assertEqual(self.n.last()[0], "success")
        self.assertIn("Bleach 1L", self.names(self.inv.table))
        self.assertEqual(self.inv.name.text(), "")                      # form cleared
        self.assertEqual(self.stat("total_items"), "1")                  # dashboard refreshed
        self.assertEqual(self.stat("total_quantity"), "12")

    def test_2_update_item_via_form(self):
        self.add_item("Bleach 1L", 12, 4, 55.5)
        self.select_row_with(self.inv.table, 1, "Bleach 1L")
        self.assertTrue(self.inv.save_button.isVisible() or self.inv.editing_id is not None)
        self.assertFalse(self.inv.quantity.isEnabled())                   # quantity locked while editing
        self.assertEqual(self.inv.name.text(), "Bleach 1L")
        self.inv.name.setText("Bleach 2L"); self.inv.reorder.setValue(9); self.inv.cost.setValue(80)
        self.inv.save_button.click()
        self.assertEqual(self.n.last()[0], "success")
        row = self.w.services.inventory.list_all("Bleach")[0]
        self.assertEqual((row["item_name"], row["reorder_level"], row["unit_cost"], row["quantity"]),
                         ("Bleach 2L", 9, 80.0, 12))

    def test_3_delete_unused_item_with_confirmation(self):
        self.add_item("Temp Item", 0)
        self.select_row_with(self.inv.table, 1, "Temp Item")
        self.n.confirm_answer = False                                     # user clicks Cancel
        self.inv.delete_button.click()
        self.assertEqual(self.inv.table.rowCount(), 1)                    # still there
        self.n.confirm_answer = True                                      # user clicks "Yes, delete"
        self.inv.delete_button.click()
        self.assertEqual(self.inv.table.rowCount(), 0)
        self.assertEqual(self.n.last()[0], "success")
        self.assertIn("confirm", self.n.kinds())

    def test_search_filters_table(self):
        self.add_item("Liquid Detergent"); self.add_item("Bleach")
        self.inv.search.setText("bleach")
        self.assertEqual(self.names(self.inv.table), ["Bleach"])
        self.inv.search.setText("zzz")
        self.assertEqual(self.inv.table.rowCount(), 0)
        self.inv.search.clear()
        self.assertEqual(self.inv.table.rowCount(), 2)

    def test_7_empty_name_shows_message_and_saves_nothing(self):
        self.w.navigate(INV)
        self.inv.name.setText("   ")
        self.inv.add_button.click()
        kind, title, text = self.n.last()
        self.assertEqual((kind, text), ("warning", "Item name is required."))
        self.assertEqual(self.inv.table.rowCount(), 0)

    def test_7_duplicate_item_message(self):
        self.add_item("Bleach"); self.add_item("bleach")
        self.assertEqual(self.n.last()[0:2], ("warning", "Duplicate record"))
        self.assertEqual(self.inv.table.rowCount(), 1)

    def test_low_stock_status_shown(self):
        self.add_item("Low One", qty=2, reorder=5)
        self.assertEqual(self.inv.table.item(0, 7).text(), "Low stock")
        self.assertEqual(self.dash.table.rowCount(), 1)
        self.assertEqual(self.stat("low_stock"), "1")


class TestCategoryAndSupplierGui(GuiBase):
    def test_category_add_update_delete_and_duplicate(self):
        self.w.navigate(CAT)
        base = self.cat.table.rowCount()
        self.cat.name.setText("Soaps"); self.cat.add_button.click()
        self.assertEqual(self.cat.table.rowCount(), base + 1)
        self.cat.name.setText("soaps"); self.cat.add_button.click()
        self.assertEqual(self.n.last()[0:2], ("warning", "Duplicate record"))
        self.select_row_with(self.cat.table, 1, "Soaps")
        self.cat.name.setText("Soaps & Co"); self.cat.save_button.click()
        self.assertIn("Soaps & Co", self.names(self.cat.table))
        self.select_row_with(self.cat.table, 1, "Soaps & Co")
        self.cat.delete_button.click()
        self.assertEqual(self.cat.table.rowCount(), base)

    def test_category_in_use_cannot_be_deleted(self):
        self.add_item("Bleach")
        self.w.navigate(CAT)
        cat_name = self.w.services.inventory.list_all()[0]["category_name"]
        self.select_row_with(self.cat.table, 1, cat_name)
        self.cat.delete_button.click()
        self.assertEqual(self.n.last()[0:2], ("warning", "Action not allowed"))

    def test_supplier_add_update_delete_validation(self):
        self.w.navigate(SUP)
        self.sup.add_button.click()                                        # empty
        self.assertEqual(self.n.last()[2], "Supplier name is required.")
        self.sup.name.setText("X"); self.sup.email.setText("bad-email"); self.sup.add_button.click()
        self.assertIn("Email address is not valid", self.n.last()[2])
        self.sup.email.setText("x@y.ph"); self.sup.contact.setText("0917 123 4567"); self.sup.add_button.click()
        self.assertEqual(self.sup.table.rowCount(), 1)
        self.select_row_with(self.sup.table, 1, "X")
        self.sup.address.setText("Davao"); self.sup.save_button.click()
        self.assertEqual(self.sup.table.item(0, 4).text(), "Davao")
        self.select_row_with(self.sup.table, 1, "X")
        self.sup.delete_button.click()
        self.assertEqual(self.sup.table.rowCount(), 0)


class TestStockGui(GuiBase):
    def setUp(self):
        super().setUp()
        self.add_supplier("CleanPro")
        self.add_item("Detergent", qty=10, reorder=5, cost=100)

    def qty(self):
        return self.w.services.inventory.list_all()[0]["quantity"]

    def test_4_stock_in_through_page(self):
        self.w.navigate(IN)
        self.assertEqual(self.sin.cost.value(), 100.0)                     # cost prefilled from item
        self.sin.quantity.setValue(5); self.sin.cost.setValue(120); self.sin.remarks.setText("delivery")
        self.assertIn("after receiving: 15", self.sin.summary_label.text())
        self.sin.save_button.click()
        self.assertEqual(self.n.last()[0], "success")
        self.assertIn("now 15", self.n.last()[2])
        self.assertEqual(self.qty(), 15)
        self.assertEqual(self.sin.recent_table.rowCount(), 1)
        self.assertEqual(self.stat("stock_in_count"), "1")
        self.assertEqual(self.stat("total_quantity"), "15")
        self.assertIn("Available: 15", self.sin.item.currentText())        # combo refreshed

    def test_5_stock_out_through_page(self):
        self.w.navigate(OUT)
        self.sout.quantity.setValue(4)
        self.assertIn("remaining after issue: 6", self.sout.summary_label.text())
        self.sout.save_button.click()
        self.assertEqual(self.n.last()[0], "success")
        self.assertEqual(self.qty(), 6)
        self.assertEqual(self.sout.recent_table.rowCount(), 1)
        self.assertEqual(self.stat("stock_out_count"), "1")

    def test_6_stock_out_more_than_available_blocked(self):
        self.w.navigate(OUT)
        self.sout.quantity.setValue(11)
        self.assertEqual(self.sout.summary_label.property("tone"), "danger")
        self.sout.save_button.click()
        kind, title, text = self.n.last()
        self.assertEqual((kind, title), ("warning", "Insufficient stock"))
        self.assertIn("Available: 10", text)
        self.assertEqual(self.qty(), 10)
        self.assertEqual(self.stat("stock_out_count"), "0")

    def test_7_zero_quantity_and_blank_purpose_rejected(self):
        self.w.navigate(IN)
        self.sin.quantity.setValue(0); self.sin.save_button.click()
        self.assertIn("at least 1", self.n.last()[2])
        self.w.navigate(OUT)
        self.sout.quantity.setValue(1); self.sout.purpose.setCurrentText("  "); self.sout.save_button.click()
        self.assertEqual(self.n.last()[2], "Purpose is required.")
        self.assertEqual(self.qty(), 10)

    def test_stock_in_without_supplier_gives_guidance(self):
        self.w.navigate(SUP)
        self.select_row_with(self.sup.table, 1, "CleanPro"); self.sup.delete_button.click()
        self.w.navigate(IN)
        self.sin.quantity.setValue(1); self.sin.save_button.click()
        self.assertIn("select a supplier", self.n.last()[2])

    def test_history_filters_and_search(self):
        self.w.navigate(IN); self.sin.quantity.setValue(5); self.sin.save_button.click()
        self.w.navigate(OUT); self.sout.quantity.setValue(2); self.sout.save_button.click()
        self.w.navigate(HIST)
        types = lambda: sorted({self.hist.table.item(r, 2).text() for r in range(self.hist.table.rowCount())})
        self.assertEqual(self.hist.table.rowCount(), 3)                    # opening + in + out
        self.hist.buttons["Stock In"].click()
        self.assertEqual(types(), ["Stock In"])
        self.hist.buttons["Stock Out"].click()
        self.assertEqual(types(), ["Stock Out"])
        self.hist.buttons["All"].click()
        self.assertEqual(self.hist.table.rowCount(), 3)
        self.hist.search.setText("nomatch")
        self.assertEqual(self.hist.table.rowCount(), 0)
        for col, title in enumerate(["Transaction ID", "Item Name", "Type", "Quantity", "Date & Time", "Remarks"]):
            self.assertEqual(self.hist.table.horizontalHeaderItem(col).text(), title)


class TestScenario8GuiPersistence(unittest.TestCase):
    def test_8_close_and_reopen_application(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "persist.db")
            w1, n1 = open_window(path)
            w1.navigate(SUP); w1.pages[SUP].name.setText("Persist Supplier"); w1.pages[SUP].add_button.click()
            w1.navigate(INV); p = w1.pages[INV]
            p.name.setText("Persist Item"); p.quantity.setValue(8); p.add_button.click()
            self.assertEqual(n1.kinds(), ["success", "success"])           # supplier + item saved
            w1.navigate(IN); w1.pages[IN].quantity.setValue(4); w1.pages[IN].cost.setValue(10)
            w1.pages[IN].save_button.click()
            self.assertEqual(n1.last()[0], "success", n1.last())
            w1.navigate(OUT); w1.pages[OUT].quantity.setValue(2); w1.pages[OUT].save_button.click()
            self.assertEqual(n1.last()[0], "success", n1.last())
            w1.close()
            del w1

            w2, n2 = open_window(path)                                     # "reopen the application"
            w2.navigate(INV)
            self.assertEqual([w2.pages[INV].table.item(r, 1).text() for r in range(w2.pages[INV].table.rowCount())],
                             ["Persist Item"])
            self.assertEqual(w2.pages[INV].table.item(0, 3).text(), "10")  # 8 + 4 - 2
            self.assertEqual(w2.pages[DASH].cards["total_quantity"].value_label.text(), "10")
            self.assertEqual(w2.pages[DASH].cards["stock_in_count"].value_label.text(), "1")
            self.assertEqual(w2.pages[DASH].cards["stock_out_count"].value_label.text(), "1")
            self.assertEqual(w2.pages[DASH].cards["total_suppliers"].value_label.text(), "1")
            w2.navigate(HIST)
            self.assertEqual(w2.pages[HIST].table.rowCount(), 3)
            w2.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
