from __future__ import annotations

from PyQt6.QtWidgets import QLineEdit

from ..widgets import Column
from .crud_page import CrudPage


class SupplierPage(CrudPage):
    page_title = "Suppliers"
    page_subtitle = "Keep track of who you buy your laundry supplies from."
    nav_icon = "supplier"
    entity = "supplier"
    form_columns = 2
    search_placeholder = "Search suppliers..."
    table_title = "All Suppliers"

    def build_form(self):
        self.name = QLineEdit(); self.name.setPlaceholderText("e.g. CleanPro Trading"); self.name.setMaxLength(100)
        self.contact = QLineEdit(); self.contact.setPlaceholderText("e.g. 0917 123 4567"); self.contact.setMaxLength(20)
        self.email = QLineEdit(); self.email.setPlaceholderText("e.g. sales@cleanpro.ph"); self.email.setMaxLength(120)
        self.address = QLineEdit(); self.address.setPlaceholderText("Street, city"); self.address.setMaxLength(200)
        self.add_field("Supplier name *", self.name)
        self.add_field("Contact number", self.contact)
        self.add_field("Email", self.email)
        self.add_field("Address", self.address)

    def columns(self):
        return [Column("ID", "supplier_id", "center"), Column("Supplier", "supplier_name", stretch=True),
                Column("Contact", "contact_number"), Column("Email", "email", stretch=True),
                Column("Address", "address", stretch=True)]

    def load_rows(self, term):
        rows = self.services.suppliers.list_all()
        t = term.lower()
        if not t:
            return rows
        return [r for r in rows if any(t in str(r[k]).lower() for k in
                                       ("supplier_name", "contact_number", "email", "address"))]

    def _values(self):
        return self.name.text(), self.contact.text(), self.email.text(), self.address.text()

    def create_record(self):
        return self.run(self.services.suppliers.create, *self._values(), success="Supplier added successfully.")

    def update_record(self, record_id):
        return self.run(self.services.suppliers.update, record_id, *self._values(),
                        success="Supplier updated successfully.")

    def delete_record(self, record_id):
        return self.run(self.services.suppliers.delete, record_id, success="Supplier deleted.")

    def fill_form(self, r):
        self.name.setText(r["supplier_name"]); self.contact.setText(r["contact_number"])
        self.email.setText(r["email"]); self.address.setText(r["address"])

    def reset_fields(self):
        for w in (self.name, self.contact, self.email, self.address):
            w.clear()

    def describe(self, r):
        return f"supplier '{r['supplier_name']}'"
