from __future__ import annotations

from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ...services import TransactionService
from ..theme import C
from ..widgets import Card, Column, DataTable, SearchBox, SegmentButton
from .base_page import BasePage

_LABELS = {"STOCK IN": "Stock In", "STOCK OUT": "Stock Out", "ADJUSTMENT": "Adjustment"}
_COLORS = {"STOCK IN": C["success"], "STOCK OUT": C["danger"], "ADJUSTMENT": C["primary"]}


class HistoryTable(DataTable):
    def format_value(self, column, value):          # overrides DataTable.format_value
        if column.key == "transaction_type":
            return _LABELS.get(value, str(value))
        return super().format_value(column, value)

    def style_item(self, item, column, record):     # overrides DataTable.style_item
        if column.key == "transaction_type":
            item.setForeground(QColor(_COLORS.get(record["transaction_type"], C["text"])))
            font = item.font(); font.setBold(True); item.setFont(font)


class HistoryPage(BasePage):
    page_title = "Transaction History"
    page_subtitle = "Every stock movement, newest first."
    nav_icon = "history"

    def __init__(self, services, notifier, parent: QWidget | None = None):
        super().__init__(services, notifier, parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = Card()
        box = QVBoxLayout(card)
        box.setContentsMargins(24, 20, 24, 16)
        box.setSpacing(14)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons = {}
        for label in TransactionService.FILTERS:
            b = SegmentButton(label)
            self.group.addButton(b)
            self.buttons[label] = b
            bar.addWidget(b)
            b.clicked.connect(self.refresh)
        self.buttons["All"].setChecked(True)
        self.count_label = QLabel("")
        self.count_label.setObjectName("countLabel")
        self.search = SearchBox("Search item or remarks...")
        self.search.textChanged.connect(lambda _t: self.refresh())
        bar.addSpacing(10)
        bar.addWidget(self.count_label)
        bar.addStretch(1)
        bar.addWidget(self.search)
        box.addLayout(bar)

        self.table = HistoryTable(
            [Column("Transaction ID", "transaction_id", "center"), Column("Item Name", "item_name", stretch=True),
             Column("Type", "transaction_type", "center"), Column("Quantity", "quantity", "right"),
             Column("Date & Time", "transaction_date", fmt=lambda v: str(v)[:16]), Column("Remarks", "remarks", stretch=True),
             Column("Reference", "reference")],
            empty_text="No transactions match your filter.")
        self.table.setMinimumHeight(320)
        box.addWidget(self.table, 1)
        outer.addWidget(card, 1)

    def current_filter(self) -> str | None:
        label = next(l for l, b in self.buttons.items() if b.isChecked())
        return TransactionService.FILTERS[label]

    def refresh(self) -> None:
        rows = self.services.transactions.list_all(self.current_filter(), self.search.text())
        self.table.load(rows)
        self.count_label.setText(f"{len(rows)} transaction{'' if len(rows) == 1 else 's'}")
