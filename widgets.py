"""Reusable widget classes.

Most of these *inherit* from a standard PyQt6 widget and add behaviour,
which is how the project demonstrates **inheritance**. Several override
inherited Qt methods (``wheelEvent``, ``paintEvent``, ``__lt__``) or
project hooks (``format_value``, ``style_item``), which demonstrates
**polymorphism**.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from PyQt6.QtCore import QDate, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QDateEdit, QDoubleSpinBox, QFrame, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .icons import icon_pixmap
from .theme import C


# ------------------------------------------------------------------ buttons
class AppButton(QPushButton):
    """Base styled button; ``variant`` selects the look in the style sheet."""
    variant = "secondary"

    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setProperty("variant", self.variant)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class PrimaryButton(AppButton):
    variant = "primary"


class SecondaryButton(AppButton):
    variant = "secondary"


class DangerButton(AppButton):
    variant = "danger"


class SegmentButton(AppButton):
    variant = "segment"

    def __init__(self, text: str, parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setCheckable(True)


# ------------------------------------------------- inputs that ignore stray scrolling
class _NoWheelMixin:
    """Scrolling the page with the mouse wheel must not silently change a value."""

    def wheelEvent(self, event):  # overrides QWidget.wheelEvent  (polymorphism)
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()


class IntSpinBox(_NoWheelMixin, QSpinBox):
    def __init__(self, maximum: int = 1_000_000, value: int = 0, parent: QWidget | None = None):
        super().__init__(parent)
        self.setRange(0, maximum)
        self.setValue(value)
        self.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.setGroupSeparatorShown(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)


class MoneySpinBox(_NoWheelMixin, QDoubleSpinBox):
    def __init__(self, maximum: float = 1_000_000.0, parent: QWidget | None = None):
        super().__init__(parent)
        self.setRange(0, maximum)
        self.setDecimals(2)
        self.setPrefix("₱ ")
        self.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        self.setGroupSeparatorShown(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)


class ComboBox(_NoWheelMixin, QComboBox):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def fill(self, entries: list[tuple[str, object]], keep_selection: bool = True) -> None:
        """Replace the entries, keeping the current choice when it still exists."""
        previous = self.currentData() if keep_selection else None
        self.blockSignals(True)
        self.clear()
        for text, data in entries:
            self.addItem(text, data)
        index = self.findData(previous) if previous is not None else -1
        self.setCurrentIndex(index if index >= 0 else (0 if entries else -1))
        self.blockSignals(False)
        if self.currentData() != previous:      # only announce a *real* change of choice
            self.currentIndexChanged.emit(self.currentIndex())


class DateField(_NoWheelMixin, QDateEdit):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setCalendarPopup(True)
        self.setDisplayFormat("yyyy-MM-dd")
        self.reset_to_today()

    def reset_to_today(self) -> None:
        today = QDate.currentDate()
        self.setMaximumDate(today)       # no future dates
        self.setDate(today)

    def update_limit(self) -> None:
        """Keep the 'no future dates' limit correct if the app stays open past midnight."""
        self.setMaximumDate(QDate.currentDate())


class SearchBox(QLineEdit):
    def __init__(self, placeholder: str = "Search...", parent: QWidget | None = None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setClearButtonEnabled(True)
        self.setMinimumWidth(260)


# ------------------------------------------------------------------- layout
class Card(QFrame):
    """White rounded container."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setFrameShape(QFrame.Shape.NoFrame)


class FormField(QWidget):
    """A label above an input, optionally with a small hint underneath."""

    def __init__(self, label: str, widget: QWidget, hint: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.widget = widget
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.label = QLabel(label)
        self.label.setObjectName("fieldLabel")
        layout.addWidget(self.label)
        layout.addWidget(widget)
        self.hint = QLabel(hint)
        self.hint.setObjectName("fieldHint")
        self.hint.setWordWrap(True)
        self.hint.setVisible(bool(hint))
        layout.addWidget(self.hint)

    def set_label(self, text: str) -> None:
        self.label.setText(text)

    def set_hint(self, text: str) -> None:
        self.hint.setText(text)
        self.hint.setVisible(bool(text))


class StatCard(Card):
    """Dashboard statistic: icon chip, big number and caption."""

    def __init__(self, icon: str, title: str, tone: str = "primary", parent: QWidget | None = None):
        super().__init__(parent)
        self.setMinimumHeight(112)
        row = QHBoxLayout(self)
        row.setContentsMargins(20, 18, 20, 18)
        row.setSpacing(16)

        chip = QFrame()
        chip.setObjectName("chip")
        chip.setProperty("tone", tone)
        chip.setFixedSize(52, 52)
        chip_layout = QVBoxLayout(chip)
        chip_layout.setContentsMargins(0, 0, 0, 0)
        glyph = QLabel()
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        color = {"warning": C["warning"], "danger": C["danger"], "success": C["success"]}.get(tone, C["primary"])
        glyph.setPixmap(icon_pixmap(icon, color, 26, 1.8))
        chip_layout.addWidget(glyph)
        row.addWidget(chip)

        col = QVBoxLayout()
        col.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("statLabel")
        self.value_label = QLabel("0")
        self.value_label.setObjectName("statValue")
        self.sub_label = QLabel("")
        self.sub_label.setObjectName("statSub")
        col.addWidget(self.title_label)
        col.addWidget(self.value_label)
        col.addWidget(self.sub_label)
        row.addLayout(col, 1)

    def set_value(self, value, sub: str = "") -> None:
        self.value_label.setText(f"{value:,}" if isinstance(value, int) else str(value))
        self.sub_label.setText(sub)
        self.sub_label.setVisible(bool(sub))


# -------------------------------------------------------------------- tables
@dataclass(frozen=True)
class Column:
    title: str
    key: str
    align: str = "left"                 # left | right | center
    stretch: bool = False               # one or two columns should absorb the free width
    fmt: Callable | None = None         # optional value -> display text


class SortItem(QTableWidgetItem):
    """Table item that sorts by its real value (numbers sort as numbers)."""

    def __lt__(self, other):            # overrides QTableWidgetItem.__lt__  (polymorphism)
        mine = self.data(Qt.ItemDataRole.UserRole)
        theirs = other.data(Qt.ItemDataRole.UserRole)
        try:
            return mine < theirs
        except TypeError:
            return str(mine) < str(theirs)


class DataTable(QTableWidget):
    """Read-only, row-selecting, sortable table fed with database rows.

    Subclasses customise it by overriding :meth:`format_value` and
    :meth:`style_item`.
    """
    ROW_ROLE = Qt.ItemDataRole.UserRole + 1
    record_selected = pyqtSignal(object)      # dict of the chosen row, or None

    def __init__(self, columns: list[Column], empty_text: str = "No records found.",
                 parent: QWidget | None = None):
        super().__init__(0, len(columns), parent)
        self.columns = columns
        self.empty_text = empty_text
        self.setHorizontalHeaderLabels([c.title for c in columns])
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setSortingEnabled(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(42)
        header = self.horizontalHeader()
        header.setHighlightSections(False)
        header.setMinimumSectionSize(60)
        header.setSortIndicatorShown(True)
        header.setStretchLastSection(False)
        header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)   # keep database order until a header is clicked
        for i, col in enumerate(columns):
            header.setSectionResizeMode(
                i, QHeaderView.ResizeMode.Stretch if col.stretch else QHeaderView.ResizeMode.ResizeToContents)
        self.itemSelectionChanged.connect(lambda: self.record_selected.emit(self.selected_record()))

    # ---- hooks for subclasses -------------------------------------------------
    def format_value(self, column: Column, value) -> str:
        if column.fmt is not None:
            return column.fmt(value)
        return "" if value is None else str(value)

    def style_item(self, item: QTableWidgetItem, column: Column, record: dict) -> None:
        """Override to colour or decorate individual cells."""

    # ---- data -----------------------------------------------------------------
    def load(self, rows) -> None:
        keep = self.selected_record()
        keep_value = keep.get(self.columns[0].key) if keep else None
        self.blockSignals(True)
        self.setSortingEnabled(False)
        self.setRowCount(0)
        self.setRowCount(len(rows))
        align = {"left": Qt.AlignmentFlag.AlignLeft, "right": Qt.AlignmentFlag.AlignRight,
                 "center": Qt.AlignmentFlag.AlignHCenter}
        reselect = -1
        for r, row in enumerate(rows):
            record = {k: row[k] for k in row.keys()}
            for c, column in enumerate(self.columns):
                raw = record.get(column.key)
                item = SortItem(self.format_value(column, raw))
                item.setData(Qt.ItemDataRole.UserRole, raw if raw is not None else "")
                item.setTextAlignment(align[column.align] | Qt.AlignmentFlag.AlignVCenter)
                if c == 0:
                    item.setData(self.ROW_ROLE, record)
                self.style_item(item, column, record)
                self.setItem(r, c, item)
            if keep_value is not None and record.get(self.columns[0].key) == keep_value:
                reselect = r
        self.setSortingEnabled(True)
        self.blockSignals(False)
        if reselect >= 0:
            self.selectRow(reselect)
        self.viewport().update()

    def selected_record(self) -> dict | None:
        rows = self.selectionModel().selectedRows() if self.selectionModel() else []
        if not rows:
            return None
        item = self.item(rows[0].row(), 0)
        return item.data(self.ROW_ROLE) if item else None

    def records(self) -> list[dict]:
        return [self.item(r, 0).data(self.ROW_ROLE) for r in range(self.rowCount())]

    def paintEvent(self, event):  # overrides QTableView.paintEvent  (polymorphism)
        super().paintEvent(event)
        if self.rowCount() == 0:
            painter = QPainter(self.viewport())
            painter.setPen(QColor(C["muted"]))
            painter.drawText(self.viewport().rect(), Qt.AlignmentFlag.AlignCenter, self.empty_text)
            painter.end()

    def sizeHint(self) -> QSize:
        return QSize(600, 260)
