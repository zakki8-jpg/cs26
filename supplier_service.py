"""Supplier management."""
from __future__ import annotations

from ..core.errors import BusinessRuleError, DuplicateError, NotFoundError
from ..core.validators import Validator
from .base import BaseService


class SupplierService(BaseService):
    def list_all(self):
        return self._db.fetch_all(
            """SELECT supplier_id, supplier_name, COALESCE(contact_number,'') AS contact_number,
                      COALESCE(email,'') AS email, COALESCE(address,'') AS address
               FROM suppliers ORDER BY supplier_name COLLATE NOCASE"""
        )

    def _clean(self, name, contact, email, address):
        return (
            Validator.clean_text(name, "Supplier name", max_len=100),
            Validator.optional_phone(contact),
            Validator.optional_email(email),
            Validator.clean_text(address, "Address", required=False, max_len=200),
        )

    def _assert_unique(self, name: str, exclude_id: int | None = None) -> None:
        row = self._db.fetch_one(
            "SELECT supplier_id FROM suppliers WHERE LOWER(supplier_name)=LOWER(?) AND supplier_id<>?",
            (name, exclude_id if exclude_id is not None else -1),
        )
        if row:
            raise DuplicateError(f"A supplier named '{name}' already exists.")

    def create(self, name, contact="", email="", address="") -> int:
        values = self._clean(name, contact, email, address)
        self._assert_unique(values[0])
        return self._db.execute(
            "INSERT INTO suppliers(supplier_name, contact_number, email, address) VALUES(?,?,?,?)",
            values,
        ).lastrowid

    def update(self, supplier_id: int, name, contact="", email="", address="") -> None:
        values = self._clean(name, contact, email, address)
        if not self._db.fetch_one("SELECT 1 FROM suppliers WHERE supplier_id=?", (supplier_id,)):
            raise NotFoundError("That supplier no longer exists.")
        self._assert_unique(values[0], supplier_id)
        self._db.execute(
            """UPDATE suppliers SET supplier_name=?, contact_number=?, email=?, address=?
               WHERE supplier_id=?""",
            (*values, supplier_id),
        )

    def delete(self, supplier_id: int) -> None:
        row = self._db.fetch_one(
            "SELECT supplier_name FROM suppliers WHERE supplier_id=?", (supplier_id,)
        )
        if not row:
            raise NotFoundError("That supplier no longer exists.")
        used = self._db.fetch_value(
            "SELECT COUNT(*) FROM purchases WHERE supplier_id=?", (supplier_id,)
        )
        if used:
            raise BusinessRuleError(
                f"'{row['supplier_name']}' has {used} stock-in record(s) and cannot be deleted."
            )
        self._db.execute("DELETE FROM suppliers WHERE supplier_id=?", (supplier_id,))
