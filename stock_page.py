"""Stock In and Stock Out pages."""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from ..widgets import (
    Card, Column, ComboBox, DataTable, DateField, FormField, IntSpinBox, MoneySpinBox, PrimaryButton,
    SecondaryButton,
)
from .base_page import BasePage
from .inventory_page import peso

PURPOSES = ["Washing / laundry operations", "Cleaning and sanitising", "Damaged or expired", "Staff / office use", "Other"]


def _short_date(value) -> str:
    return str(value)[:16]


class StockFormPage(BasePage):
    """Shared layout for recording a stock movement.

    Subclasses place their own fields (``layout_fields``), describe the live
    summary strip (``summary``) and perform the save (``submit``).
    """
    kind = "STOCK IN"
    recent_title = "Recent transactions"
    save_text = "Save"

    def __init__(self, services, notifier, parent: QWidget | None = None):
        super().__init__(services, notifier, parent)
        self._items = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(18)

        # shared widgets
        self.item = ComboBox()
        self.quantity = IntSpinBox()
        self.date = DateField()
        self.remarks = QLineEdit(); self.remarks.setPlaceholderText("Optional notes"); self.remarks.setMaxLength(250)

        card = Card()
        box = QVBoxLayout(card)
        box.setContentsMargins(24, 20, 24, 20)
        box.setSpacing(14)
        title = QLabel(self.page_title_for_form())
        title.setObjectName("cardTitle")
        box.addWidget(title)
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(18)
        self.grid.setVerticalSpacing(12)
        for c in range(3):
            self.grid.setColumnStretch(c, 1)
        box.addLayout(self.grid)
        self.layout_fields()

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("summary")
        self.summary_label.setProperty("tone", "neutral")
        box.addWidget(self.summary_label)

        row = QHBoxLayout()
        self.save_button = PrimaryButton(self.save_text)
        self.clear_button = SecondaryButton("Clear")
        self.save_button.clicked.connect(self.on_save)
        self.clear_button.clicked.connect(self.clear_form)
        row.addWidget(self.save_button)
        row.addWidget(self.clear_button)
        row.addStretch(1)
        box.addLayout(row)
        outer.addWidget(card)

        recent = Card()
        rbox = QVBoxLayout(recent)
        rbox.setContentsMargins(24, 20, 24, 16)
        rbox.setSpacing(12)
        rtitle = QLabel(self.recent_title)
        rtitle.setObjectName("cardTitle")
        rbox.addWidget(rtitle)
        self.recent_table = DataTable(
            [Column("ID", "transaction_id", "center"), Column("Date & Time", "transaction_date", fmt=_short_date),
             Column("Item", "item_name", stretch=True), Column("Quantity", "quantity", "right"),
             Column("Unit", "unit"), Column("Remarks", "remarks", stretch=True)],
            empty_text="Nothing recorded yet.")
        self.recent_table.setMinimumHeight(170)
        rbox.addWidget(self.recent_table, 1)
        outer.addWidget(recent, 1)

        for signal in (self.item.currentIndexChanged, self.quantity.valueChanged):
            signal.connect(lambda *_: self.update_summary())

    # ----------------------------------------------------------------- hooks
    def page_title_for_form(self) -> str:
        raise NotImplementedError

    def layout_fields(self) -> None:
        raise NotImplementedError

    def summary(self) -> tuple[str, str]:
        raise NotImplementedError

    def submit(self):
        raise NotImplementedError

    def reset_extra_fields(self) -> None:
        """Optional: reset subclass-specific fields."""

    # ---------------------------------------------------------------- helpers
    def place(self, label: str, widget: QWidget, row: int, col: int, span: int = 1, hint: str = "") -> FormField:
        field = FormField(label, widget, hint)
        self.grid.addWidget(field, row, col, 1, span, Qt.AlignmentFlag.AlignTop)
        return field

    def current_item(self):
        item_id = self.item.currentData()
        if item_id is None:
            return None
        return next((r for r in self._items if r["item_id"] == item_id), None)

    def set_summary(self, text: str, tone: str = "neutral") -> None:
        self.summary_label.setText(text)
        self.summary_label.setProperty("tone", tone)
        self.summary_label.style().unpolish(self.summary_label)
        self.summary_label.style().polish(self.summary_label)

    def update_summary(self) -> None:
        text, tone = self.summary()
        self.set_summary(text, tone)

    # ---------------------------------------------------------------- actions
    def refresh(self) -> None:
        self._items = self.services.inventory.options()
        self.item.fill([(f"{r['item_name']}  (Available: {r['quantity']:,} {r['unit']})", r["item_id"])
                        for r in self._items])
        self.refresh_extra()
        self.date.update_limit()
        self.recent_table.load(self.services.stock.list_all(self.kind))
        self.update_summary()

    def refresh_extra(self) -> None:
        """Optional: reload subclass-specific combo boxes."""

    def clear_form(self) -> None:
        self.quantity.setValue(0)
        self.remarks.clear()
        self.date.reset_to_today()
        self.reset_extra_fields()
        self.update_summary()

    def on_save(self) -> None:
        ok, _ = self.submit()
        if ok:
            self.quantity.setValue(0)
            self.remarks.clear()
            self.data_changed.emit()


class StockInPage(StockFormPage):
    page_title = "Stock In"
    page_subtitle = "Record supplies received from a supplier."
    nav_icon = "stock_in"
    kind = "STOCK IN"
    recent_title = "Recent Stock In"
    save_text = "Record Stock In"

    def page_title_for_form(self):
        return "New stock-in transaction"

    def layout_fields(self):
        self.supplier = ComboBox()
        self.cost = MoneySpinBox()
        self.place("Supplier *", self.supplier, 0, 0)
        self.place("Inventory item *", self.item, 0, 1, 2)
        self.place("Quantity received *", self.quantity, 1, 0)
        self.place("Unit cost *", self.cost, 1, 1)
        self.place("Date received *", self.date, 1, 2)
        self.place("Remarks", self.remarks, 2, 0, 3)
        self.cost.valueChanged.connect(lambda *_: self.update_summary())
        self.item.currentIndexChanged.connect(self._load_cost)

    def _load_cost(self, *_):
        row = self.current_item()
        if row is not None:
            self.cost.setValue(row["unit_cost"])

    def refresh_extra(self):
        self.supplier.fill([(r["supplier_name"], r["supplier_id"]) for r in self.services.suppliers.list_all()])

    def summary(self):
        row = self.current_item()
        if row is None:
            return "Add an inventory item first, then record stock for it.", "neutral"
        qty = self.quantity.value()
        total = qty * self.cost.value()
        return (f"Current stock: {row['quantity']:,} {row['unit']}   →   after receiving: "
                f"{row['quantity'] + qty:,} {row['unit']}     |     Total cost: {peso(total)}"), "success" if qty else "neutral"

    def submit(self):
        return self.run(
            self.services.stock.record_stock_in, self.supplier.currentData(), self.item.currentData(),
            self.quantity.value(), self.cost.value(), self.date.date().toPyDate(), self.remarks.text(),
            success=lambda r: (f"Stock in recorded: +{r.quantity:,} {r.unit} of {r.item_name} "
                               f"(now {r.new_quantity:,}). Purchase #{r.reference_id}, total {peso(r.total_amount)}."))

    def reset_extra_fields(self):
        self._load_cost()


class StockOutPage(StockFormPage):
    page_title = "Stock Out"
    page_subtitle = "Record supplies used by the laundry shop."
    nav_icon = "stock_out"
    kind = "STOCK OUT"
    recent_title = "Recent Stock Out"
    save_text = "Record Stock Out"

    def page_title_for_form(self):
        return "New stock-out transaction"

    def layout_fields(self):
        self.purpose = ComboBox(); self.purpose.setEditable(True); self.purpose.addItems(PURPOSES)
        self.purpose.lineEdit().setMaxLength(100)
        self.place("Inventory item *", self.item, 0, 0, 2)
        self.place("Date issued *", self.date, 0, 2)
        self.place("Quantity issued *", self.quantity, 1, 0)
        self.place("Purpose *", self.purpose, 1, 1, 2)
        self.place("Remarks", self.remarks, 2, 0, 3)

    def summary(self):
        row = self.current_item()
        if row is None:
            return "Add an inventory item first, then record usage for it.", "neutral"
        qty = self.quantity.value()
        left = row["quantity"] - qty
        if left < 0:
            return (f"Not enough stock: only {row['quantity']:,} {row['unit']} available, "
                    f"but {qty:,} requested."), "danger"
        return (f"Available: {row['quantity']:,} {row['unit']}   →   remaining after issue: "
                f"{left:,} {row['unit']}"), "neutral"

    def submit(self):
        return self.run(
            self.services.stock.record_stock_out, self.item.currentData(), self.quantity.value(),
            self.purpose.currentText(), self.date.date().toPyDate(), self.remarks.text(),
            success=lambda r: (f"Stock out recorded: -{r.quantity:,} {r.unit} of {r.item_name} "
                               f"(now {r.new_quantity:,}). Issue #{r.reference_id}."))

    def reset_extra_fields(self):
        self.purpose.setCurrentIndex(0)
