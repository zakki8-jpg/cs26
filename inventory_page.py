from __future__ import annotations

from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QLineEdit

from ...services import InventoryService
from ..theme import C
from ..widgets import Column, ComboBox, DataTable, IntSpinBox, MoneySpinBox
from .crud_page import CrudPage

COMMON_UNITS = ["pcs", "bottle", "pack", "box", "sack", "kg", "liter", "gallon", "roll", "bag"]


def peso(value) -> str:
    return f"₱{float(value):,.2f}"


class InventoryTable(DataTable):
    """Colours the status / quantity cells (overrides ``style_item``)."""
    _TONES = {"Out of stock": C["danger"], "Low stock": C["warning"], "In stock": C["success"]}

    def style_item(self, item, column, record):
        if column.key in ("status", "quantity"):
            tone = self._TONES.get(record["status"])
            if tone:
                item.setForeground(QColor(tone))
                font = item.font(); font.setBold(True); item.setFont(font)


class InventoryPage(CrudPage):
    page_title = "Inventory"
    page_subtitle = "Add, search and maintain every supply item in your shop."
    nav_icon = "inventory"
    entity = "item"
    form_columns = 3
    search_placeholder = "Search by name, category or unit..."
    table_title = "Inventory Items"

    def build_form(self):
        self.name = QLineEdit(); self.name.setPlaceholderText("e.g. Liquid Detergent 5L"); self.name.setMaxLength(100)
        self.category = ComboBox()
        self.unit = ComboBox(); self.unit.setEditable(True); self.unit.addItems(COMMON_UNITS)
        self.unit.lineEdit().setMaxLength(20)
        self.quantity = IntSpinBox()
        self.reorder = IntSpinBox(value=5)
        self.cost = MoneySpinBox()
        self.add_field("Item name *", self.name)
        self.add_field("Category *", self.category)
        self.add_field("Unit *", self.unit)
        self.quantity_field = self.add_field("Opening quantity", self.quantity)
        self.add_field("Reorder level", self.reorder, "Low-stock alert when quantity falls to this level")
        self.add_field("Unit cost", self.cost, "Cost per single unit, in pesos")

    def columns(self):
        return [Column("ID", "item_id", "center"), Column("Item", "item_name", stretch=True),
                Column("Category", "category_name"), Column("Quantity", "quantity", "right"),
                Column("Unit", "unit"), Column("Reorder Level", "reorder_level", "right"),
                Column("Unit Cost", "unit_cost", "right", fmt=peso), Column("Status", "status", "center")]

    def make_table(self):
        return InventoryTable(self.columns(), empty_text="No inventory items found.")

    def load_rows(self, term):
        out = []
        for r in self.services.inventory.list_all(term):
            d = {k: r[k] for k in r.keys()}
            d["status"] = InventoryService.status_of(d["quantity"], d["reorder_level"])
            out.append(d)
        return out

    def refresh_choices(self):
        rows = self.services.categories.list_all()
        self.category.fill([(r["category_name"], r["category_id"]) for r in rows])

    def on_editing_changed(self, editing):
        self.quantity.setEnabled(not editing)
        self.quantity_field.set_label("Current quantity" if editing else "Opening quantity")
        self.quantity_field.set_hint("Changed only through Stock In / Stock Out" if editing else
                                     "Starting stock; logged as an opening balance")

    def create_record(self):
        return self.run(self.services.inventory.create, self.name.text(), self.category.currentData(),
                        self.unit.currentText(), self.quantity.value(), self.reorder.value(), self.cost.value(),
                        success="Inventory item added successfully.")

    def update_record(self, record_id):
        return self.run(self.services.inventory.update, record_id, self.name.text(), self.category.currentData(),
                        self.unit.currentText(), self.reorder.value(), self.cost.value(),
                        success="Inventory item updated successfully.")

    def delete_record(self, record_id):
        return self.run(self.services.inventory.delete, record_id, success="Inventory item deleted.")

    def fill_form(self, r):
        self.name.setText(r["item_name"])
        self.category.setCurrentIndex(max(0, self.category.findData(r["category_id"])))
        self.unit.setCurrentText(r["unit"])
        self.quantity.setValue(r["quantity"]); self.reorder.setValue(r["reorder_level"])
        self.cost.setValue(r["unit_cost"])

    def reset_fields(self):
        self.name.clear(); self.unit.setCurrentIndex(0); self.quantity.setValue(0)
        self.reorder.setValue(5); self.cost.setValue(0)

    def describe(self, r):
        extra = f" (it still has {r['quantity']:,} {r['unit']} in stock)" if r["quantity"] else ""
        return f"item '{r['item_name']}'{extra}"
