from __future__ import annotations

from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..theme import C
from ..widgets import Card, Column, DataTable, StatCard
from .base_page import BasePage


class LowStockTable(DataTable):
    def style_item(self, item, column, record):
        if column.key in ("quantity", "alert"):
            item.setForeground(QColor(C["danger"] if record["quantity"] <= 0 else C["warning"]))
            font = item.font(); font.setBold(True); item.setFont(font)


class DashboardPage(BasePage):
    page_title = "Dashboard"
    page_subtitle = "Overview of your laundry shop inventory."
    nav_icon = "dashboard"

    def __init__(self, services, notifier, parent: QWidget | None = None):
        super().__init__(services, notifier, parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(18)

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(18)
        self.cards = {
            "total_items": StatCard("inventory", "Total Inventory Items"),
            "total_quantity": StatCard("layers", "Total Stock Quantity"),
            "low_stock": StatCard("warning", "Low-Stock Items", "warning"),
            "total_suppliers": StatCard("supplier", "Total Suppliers"),
            "stock_in_count": StatCard("stock_in", "Stock-In Transactions", "success"),
            "stock_out_count": StatCard("stock_out", "Stock-Out Transactions", "danger"),
        }
        for i, card in enumerate(self.cards.values()):
            grid.addWidget(card, i // 3, i % 3)
            grid.setColumnStretch(i % 3, 1)
        outer.addLayout(grid)

        panel = Card()
        box = QVBoxLayout(panel)
        box.setContentsMargins(24, 20, 24, 16)
        box.setSpacing(12)
        head = QHBoxLayout()
        title = QLabel("Low-Stock Alerts")
        title.setObjectName("cardTitle")
        self.alert_count = QLabel("")
        self.alert_count.setObjectName("countLabel")
        head.addWidget(title); head.addWidget(self.alert_count); head.addStretch(1)
        box.addLayout(head)
        self.table = LowStockTable(
            [Column("Item Name", "item_name", stretch=True), Column("Available Quantity", "quantity", "right"),
             Column("Unit", "unit"), Column("Reorder Level", "reorder_level", "right"),
             Column("Alert", "alert", "center")],
            empty_text="All items are above their reorder level. Nothing needs restocking.")
        self.table.setMinimumHeight(200)
        box.addWidget(self.table, 1)
        outer.addWidget(panel, 1)

    def refresh(self) -> None:
        stats = self.services.dashboard.stats()
        self.cards["total_items"].set_value(stats["total_items"], "item types in inventory")
        self.cards["total_quantity"].set_value(stats["total_quantity"], "units on hand")
        self.cards["low_stock"].set_value(stats["low_stock"], "at or below reorder level")
        self.cards["total_suppliers"].set_value(stats["total_suppliers"], "registered suppliers")
        self.cards["stock_in_count"].set_value(stats["stock_in_count"], "supplies received")
        self.cards["stock_out_count"].set_value(stats["stock_out_count"], "supplies issued")
        rows = []
        for r in self.services.dashboard.list_all():
            d = {k: r[k] for k in r.keys()}
            d["alert"] = "Out of stock" if d["quantity"] <= 0 else "Low stock"
            rows.append(d)
        self.table.load(rows)
        self.alert_count.setText(f"{len(rows)} item{'' if len(rows) == 1 else 's'} need attention" if rows else "")
