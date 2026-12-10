from __future__ import annotations

from PyQt6.QtWidgets import QLineEdit

from ..widgets import Column
from .crud_page import CrudPage


class CategoryPage(CrudPage):
    page_title = "Categories"
    page_subtitle = "Group your supplies so they are easy to find and report on."
    nav_icon = "category"
    entity = "category"
    form_columns = 2
    search_placeholder = "Search categories..."
    table_title = "All Categories"

    def build_form(self):
        self.name = QLineEdit(); self.name.setPlaceholderText("e.g. Laundry Detergent"); self.name.setMaxLength(60)
        self.description = QLineEdit(); self.description.setPlaceholderText("Short description (optional)")
        self.description.setMaxLength(200)
        self.add_field("Category name *", self.name)
        self.add_field("Description", self.description)

    def columns(self):
        return [Column("ID", "category_id", "center"), Column("Category", "category_name", stretch=True),
                Column("Description", "description", stretch=True),
                Column("Items", "item_count", "right")]

    def load_rows(self, term):
        rows = self.services.categories.list_all()
        t = term.lower()
        return [r for r in rows if t in r["category_name"].lower() or t in r["description"].lower()] if t else rows

    def create_record(self):
        return self.run(self.services.categories.create, self.name.text(), self.description.text(),
                        success="Category added successfully.")

    def update_record(self, record_id):
        return self.run(self.services.categories.update, record_id, self.name.text(), self.description.text(),
                        success="Category updated successfully.")

    def delete_record(self, record_id):
        return self.run(self.services.categories.delete, record_id, success="Category deleted.")

    def fill_form(self, r):
        self.name.setText(r["category_name"]); self.description.setText(r["description"])

    def reset_fields(self):
        self.name.clear(); self.description.clear()

    def describe(self, r):
        return f"category '{r['category_name']}'"
