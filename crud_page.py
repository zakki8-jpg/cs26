"""Template for list + form pages (Inventory, Categories, Suppliers)."""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..widgets import Card, Column, DangerButton, DataTable, FormField, PrimaryButton, SearchBox, SecondaryButton
from .base_page import BasePage


class CrudPage(BasePage):
    """Form on top, searchable table below.

    This is the *template method* pattern: ``CrudPage`` owns the layout and the
    add / save / delete / clear workflow, and subclasses only fill in the small
    abstract hooks (``build_form``, ``columns``, ``create_record`` ...).
    """
    entity = "record"            # e.g. "item"  -> "Add item"
    form_columns = 3
    search_placeholder = "Search..."
    table_title = "Records"

    def __init__(self, services, notifier, parent: QWidget | None = None):
        super().__init__(services, notifier, parent)
        self.editing_id: int | None = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(18)

        # ---- form card -------------------------------------------------------
        self.form_card = Card()
        form_box = QVBoxLayout(self.form_card)
        form_box.setContentsMargins(24, 20, 24, 20)
        form_box.setSpacing(14)
        self.form_title = QLabel()
        self.form_title.setObjectName("cardTitle")
        form_box.addWidget(self.form_title)
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(18)
        self.grid.setVerticalSpacing(12)
        for col in range(self.form_columns):
            self.grid.setColumnStretch(col, 1)
        form_box.addLayout(self.grid)
        self._next_cell = 0
        self.build_form()

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.add_button = PrimaryButton(f"Add {self.entity}")
        self.save_button = PrimaryButton("Save Changes")
        self.delete_button = DangerButton(f"Delete {self.entity}")
        self.clear_button = SecondaryButton("Clear")
        self.add_button.clicked.connect(self.on_add)
        self.save_button.clicked.connect(self.on_save)
        self.delete_button.clicked.connect(self.on_delete)
        self.clear_button.clicked.connect(self.clear_form)
        for b in (self.add_button, self.save_button, self.clear_button):
            buttons.addWidget(b)
        buttons.addStretch(1)
        buttons.addWidget(self.delete_button)
        form_box.addLayout(buttons)
        outer.addWidget(self.form_card)

        # ---- table card ------------------------------------------------------
        self.table_card = Card()
        table_box = QVBoxLayout(self.table_card)
        table_box.setContentsMargins(24, 20, 24, 16)
        table_box.setSpacing(12)
        top = QHBoxLayout()
        title = QLabel(self.table_title)
        title.setObjectName("cardTitle")
        self.count_label = QLabel("")
        self.count_label.setObjectName("countLabel")
        self.search = SearchBox(self.search_placeholder)
        self.search.textChanged.connect(lambda _text: self.load_table())
        top.addWidget(title)
        top.addWidget(self.count_label)
        top.addStretch(1)
        top.addWidget(self.search)
        table_box.addLayout(top)
        self.table = self.make_table()
        self.table.setMinimumHeight(200)
        self.table.record_selected.connect(self.on_row_selected)
        table_box.addWidget(self.table, 1)
        outer.addWidget(self.table_card, 1)

        self.set_editing(None)

    # ---------------------------------------------------------------- hooks
    def build_form(self) -> None:
        raise NotImplementedError

    def columns(self) -> list[Column]:
        raise NotImplementedError

    def make_table(self) -> DataTable:
        """Factory method: subclasses may return a specialised DataTable."""
        return DataTable(self.columns(), empty_text=f"No {self.entity}s found.")

    def load_rows(self, term: str):
        raise NotImplementedError

    def create_record(self):            # -> (ok, result)
        raise NotImplementedError

    def update_record(self, record_id: int):
        raise NotImplementedError

    def delete_record(self, record_id: int):
        raise NotImplementedError

    def fill_form(self, record: dict) -> None:
        raise NotImplementedError

    def reset_fields(self) -> None:
        raise NotImplementedError

    def describe(self, record: dict) -> str:
        return f"this {self.entity}"

    def refresh_choices(self) -> None:
        """Reload combo boxes that depend on other tables (optional)."""

    def on_editing_changed(self, editing: bool) -> None:
        """Optional hook, e.g. to lock fields while editing."""

    # ---------------------------------------------------------------- layout
    def add_field(self, label: str, widget: QWidget, hint: str = "", colspan: int = 1) -> FormField:
        field = FormField(label, widget, hint)
        row, col = divmod(self._next_cell, self.form_columns)
        if col + colspan > self.form_columns:      # does not fit on this row
            row, col = row + 1, 0
            self._next_cell = row * self.form_columns
        self.grid.addWidget(field, row, col, 1, colspan, Qt.AlignmentFlag.AlignTop)
        self._next_cell += colspan
        return field

    # ---------------------------------------------------------------- actions
    def refresh(self) -> None:
        self.refresh_choices()
        self.load_table()

    def load_table(self) -> None:
        rows = self.load_rows(self.search.text().strip())
        self.table.load(rows)
        total = len(rows)
        self.count_label.setText(f"{total} {self.entity}{'' if total == 1 else 's'}")

    def set_editing(self, record_id: int | None) -> None:
        self.editing_id = record_id
        editing = record_id is not None
        self.form_title.setText(f"Edit {self.entity}" if editing else f"Add new {self.entity}")
        self.add_button.setVisible(not editing)
        self.save_button.setVisible(editing)
        self.delete_button.setVisible(editing)
        self.clear_button.setText("Cancel" if editing else "Clear")
        self.on_editing_changed(editing)

    def on_row_selected(self, record) -> None:
        if record is None:
            return
        self.fill_form(record)
        self.set_editing(record[self.table.columns[0].key])

    def clear_form(self) -> None:
        self.reset_fields()
        self.table.clearSelection()
        self.set_editing(None)

    def on_add(self) -> None:
        ok, _ = self.create_record()
        if ok:
            self.clear_form()
            self.data_changed.emit()

    def on_save(self) -> None:
        if self.editing_id is None:
            self.notify.warning("Nothing selected", f"Select a {self.entity} from the table first.")
            return
        ok, _ = self.update_record(self.editing_id)
        if ok:
            self.clear_form()
            self.data_changed.emit()

    def on_delete(self) -> None:
        record = self.table.selected_record()
        if self.editing_id is None or record is None:
            self.notify.warning("Nothing selected", f"Select a {self.entity} from the table first.")
            return
        if not self.notify.confirm(f"Delete {self.entity}",
                                   f"Delete {self.describe(record)}?\nThis cannot be undone."):
            return
        ok, _ = self.delete_record(self.editing_id)
        if ok:
            self.clear_form()
            self.data_changed.emit()
