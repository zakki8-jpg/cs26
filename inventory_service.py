"""Inventory item management."""
from __future__ import annotations

from datetime import datetime

from ..core.errors import BusinessRuleError, DuplicateError, NotFoundError, ValidationError
from ..core.validators import MAX_QUANTITY, Validator
from .base import BaseService


class InventoryService(BaseService):
    _SELECT = """SELECT i.item_id, i.item_name, c.category_name, i.category_id, i.quantity,
                        i.unit, i.reorder_level, i.unit_cost
                 FROM inventory i JOIN categories c ON c.category_id = i.category_id"""

    def list_all(self, search: str = ""):
        """All items, optionally filtered by name / category / unit."""
        term = f"%{(search or '').strip()}%"
        return self._db.fetch_all(
            self._SELECT
            + """ WHERE i.item_name LIKE ? OR c.category_name LIKE ? OR i.unit LIKE ?
                  ORDER BY i.item_name COLLATE NOCASE""",
            (term, term, term),
        )

    def get(self, item_id: int):
        row = self._db.fetch_one(self._SELECT + " WHERE i.item_id=?", (item_id,))
        if not row:
            raise NotFoundError("That inventory item no longer exists.")
        return row

    # ------------------------------------------------------------- validation
    def _clean(self, name, category_id, unit, reorder_level, unit_cost):
        name = Validator.clean_text(name, "Item name", max_len=100)
        unit = Validator.clean_text(unit, "Unit", max_len=20)
        if category_id is None or category_id == "":
            raise ValidationError("Please select a category.")
        reorder = Validator.parse_int(reorder_level, "Reorder level")
        cost = Validator.parse_money(unit_cost, "Unit cost")
        if not self._db.fetch_one("SELECT 1 FROM categories WHERE category_id=?", (category_id,)):
            raise NotFoundError("The selected category no longer exists.")
        return name, unit, reorder, cost

    def _assert_unique(self, name: str, exclude_id: int | None = None) -> None:
        row = self._db.fetch_one(
            "SELECT item_id FROM inventory WHERE LOWER(item_name)=LOWER(?) AND item_id<>?",
            (name, exclude_id if exclude_id is not None else -1),
        )
        if row:
            raise DuplicateError(f"An inventory item named '{name}' already exists.")

    # ------------------------------------------------------------------- CRUD
    def create(self, name, category_id, unit, quantity, reorder_level, unit_cost) -> int:
        """Add an item. A non-zero opening quantity is logged as an ADJUSTMENT
        in the same database transaction, so stock never exists without history."""
        name, unit, reorder, cost = self._clean(name, category_id, unit, reorder_level, unit_cost)
        qty = Validator.parse_int(quantity, "Quantity", min_value=0, max_value=MAX_QUANTITY)
        self._assert_unique(name)
        with self._db.transaction():
            item_id = self._db.execute(
                """INSERT INTO inventory(item_name, category_id, quantity, unit, reorder_level, unit_cost)
                   VALUES(?,?,?,?,?,?)""",
                (name, category_id, qty, unit, reorder, cost),
            ).lastrowid
            if qty > 0:
                self._db.execute(
                    """INSERT INTO transactions(item_id, user_id, transaction_type, quantity,
                           transaction_date, source_type, source_id, remarks)
                       VALUES(?,?,'ADJUSTMENT',?,?,'OPENING BALANCE',?,?)""",
                    (item_id, self._current_user_id(), qty,
                     f"{datetime.now():%Y-%m-%d %H:%M:%S}", item_id, "Opening balance"),
                )
        return item_id

    def update(self, item_id: int, name, category_id, unit, reorder_level, unit_cost) -> None:
        """Edit item details. Quantity is *not* editable here; it only changes
        through Stock In / Stock Out so the history always adds up."""
        name, unit, reorder, cost = self._clean(name, category_id, unit, reorder_level, unit_cost)
        if not self._db.fetch_one("SELECT 1 FROM inventory WHERE item_id=?", (item_id,)):
            raise NotFoundError("That inventory item no longer exists.")
        self._assert_unique(name, item_id)
        self._db.execute(
            """UPDATE inventory SET item_name=?, category_id=?, unit=?, reorder_level=?, unit_cost=?
               WHERE item_id=?""",
            (name, category_id, unit, reorder, cost, item_id),
        )

    def delete(self, item_id: int) -> None:
        """Delete an item that has never been stocked in or out."""
        with self._db.transaction():
            item = self._db.fetch_one("SELECT item_name FROM inventory WHERE item_id=?", (item_id,))
            if not item:
                raise NotFoundError("That inventory item no longer exists.")
            used = self._db.fetch_value(
                """SELECT (SELECT COUNT(*) FROM purchase_details    WHERE item_id=?)
                        + (SELECT COUNT(*) FROM stock_issue_details WHERE item_id=?)
                        + (SELECT COUNT(*) FROM transactions
                             WHERE item_id=? AND transaction_type<>'ADJUSTMENT')""",
                (item_id, item_id, item_id),
            )
            if used:
                raise BusinessRuleError(
                    f"'{item['item_name']}' already has stock-in/stock-out history, so it cannot be "
                    "deleted. Set its quantity to zero through Stock Out instead."
                )
            # only an opening-balance adjustment can remain; remove it with the item
            self._db.execute("DELETE FROM transactions WHERE item_id=?", (item_id,))
            self._db.execute("DELETE FROM inventory WHERE item_id=?", (item_id,))

    # ---------------------------------------------------------------- helpers
    def options(self):
        """Lightweight list for combo boxes."""
        return self._db.fetch_all(
            "SELECT item_id, item_name, quantity, unit, unit_cost FROM inventory "
            "ORDER BY item_name COLLATE NOCASE"
        )

    @staticmethod
    def status_of(quantity: int, reorder_level: int) -> str:
        if quantity <= 0:
            return "Out of stock"
        if quantity <= reorder_level:
            return "Low stock"
        return "In stock"
