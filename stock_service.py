"""Stock-in and stock-out transactions.

Both operations touch several tables, so each one runs inside a single
``DatabaseManager.transaction()`` block: either every step succeeds and is
committed together, or any failure rolls everything back.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..core.errors import InsufficientStockError, NotFoundError, BusinessRuleError
from ..core.validators import MAX_QUANTITY, MAX_STOCK_LEVEL, Validator
from .base import BaseService


@dataclass(frozen=True)
class StockResult:
    """What the GUI needs to show after a successful transaction."""
    reference_id: int          # purchase_id or issue_id
    transaction_id: int
    item_name: str
    unit: str
    quantity: int
    new_quantity: int
    total_amount: float = 0.0


class StockService(BaseService):
    def list_all(self, kind: str = "STOCK IN", limit: int = 12):
        """Most recent transactions of one kind (used by the 'recent' tables)."""
        return self._db.fetch_all(
            """SELECT t.transaction_id, t.transaction_date, i.item_name, t.quantity, i.unit,
                      COALESCE(t.remarks,'') AS remarks
               FROM transactions t JOIN inventory i ON i.item_id = t.item_id
               WHERE t.transaction_type = ?
               ORDER BY t.transaction_id DESC LIMIT ?""",
            (kind, limit),
        )

    # ---------------------------------------------------------------- stock in
    def record_stock_in(self, supplier_id, item_id, quantity, unit_cost, date, remarks="") -> StockResult:
        if supplier_id is None:
            raise NotFoundError("Please select a supplier. Add one in the Suppliers page if the list is empty.")
        if item_id is None:
            raise NotFoundError("Please select an inventory item. Add one in the Inventory page if the list is empty.")
        qty = Validator.parse_int(quantity, "Quantity received", min_value=1, max_value=MAX_QUANTITY)
        cost = Validator.parse_money(unit_cost, "Unit cost", allow_zero=False)
        when = Validator.parse_date(date, "Date received")
        remarks = Validator.clean_text(remarks, "Remarks", required=False, max_len=250)
        subtotal = round(qty * cost, 2)

        with self._db.transaction():
            if not self._db.fetch_one("SELECT 1 FROM suppliers WHERE supplier_id=?", (supplier_id,)):
                raise NotFoundError("The selected supplier no longer exists.")
            item = self._db.fetch_one(
                "SELECT item_name, unit, quantity FROM inventory WHERE item_id=?", (item_id,)
            )
            if not item:
                raise NotFoundError("The selected inventory item no longer exists.")
            new_quantity = item["quantity"] + qty
            if new_quantity > MAX_STOCK_LEVEL:
                raise BusinessRuleError(
                    f"This would raise '{item['item_name']}' above the maximum stock level "
                    f"of {MAX_STOCK_LEVEL:,}."
                )
            user_id = self._current_user_id()
            # 1. purchase record
            purchase_id = self._db.execute(
                """INSERT INTO purchases(supplier_id, user_id, purchase_date, total_amount, remarks)
                   VALUES(?,?,?,?,?)""",
                (supplier_id, user_id, when, subtotal, remarks),
            ).lastrowid
            # 2. purchase detail record
            self._db.execute(
                """INSERT INTO purchase_details(purchase_id, item_id, quantity, unit_cost, subtotal)
                   VALUES(?,?,?,?,?)""",
                (purchase_id, item_id, qty, cost, subtotal),
            )
            # 3. increase inventory (latest purchase price becomes the item's unit cost)
            self._increase_inventory(item_id, qty, cost)
            # 4. transaction history
            transaction_id = self._log_transaction(
                item_id, user_id, "STOCK IN", qty, when, "PURCHASE", purchase_id, remarks
            )
        # 5. the `with` block above COMMITs; any exception inside it ROLLS BACK
        return StockResult(purchase_id, transaction_id, item["item_name"], item["unit"],
                           qty, new_quantity, subtotal)

    # --------------------------------------------------------------- stock out
    def record_stock_out(self, item_id, quantity, purpose, date, remarks="") -> StockResult:
        if item_id is None:
            raise NotFoundError("Please select an inventory item. Add one in the Inventory page if the list is empty.")
        qty = Validator.parse_int(quantity, "Quantity issued", min_value=1, max_value=MAX_QUANTITY)
        purpose = Validator.clean_text(purpose, "Purpose", max_len=100)
        when = Validator.parse_date(date, "Date issued")
        remarks = Validator.clean_text(remarks, "Remarks", required=False, max_len=250)
        history_note = f"{purpose} - {remarks}" if remarks else purpose

        with self._db.transaction():
            # 1. check available inventory (inside the transaction, so it cannot change under us)
            item = self._db.fetch_one(
                "SELECT item_name, unit, quantity FROM inventory WHERE item_id=?", (item_id,)
            )
            if not item:
                raise NotFoundError("The selected inventory item no longer exists.")
            # 2. refuse if not enough stock
            if qty > item["quantity"]:
                raise InsufficientStockError(item["item_name"], item["quantity"], qty, item["unit"])
            user_id = self._current_user_id()
            # 3. stock issue record
            issue_id = self._db.execute(
                "INSERT INTO stock_issues(user_id, issue_date, purpose, remarks) VALUES(?,?,?,?)",
                (user_id, when, purpose, remarks),
            ).lastrowid
            # 4. stock issue detail record
            self._db.execute(
                "INSERT INTO stock_issue_details(issue_id, item_id, quantity) VALUES(?,?,?)",
                (issue_id, item_id, qty),
            )
            # 5. decrease inventory (guarded so quantity can never go negative)
            self._decrease_inventory(item_id, qty, item)
            # 6. transaction history
            transaction_id = self._log_transaction(
                item_id, user_id, "STOCK OUT", qty, when, "STOCK ISSUE", issue_id, history_note
            )
        # 7. COMMIT happens when the `with` block exits cleanly
        return StockResult(issue_id, transaction_id, item["item_name"], item["unit"],
                           qty, item["quantity"] - qty)

    # ------------------------------------------------------- internal helpers
    def _increase_inventory(self, item_id: int, qty: int, unit_cost: float) -> None:
        self._db.execute(
            "UPDATE inventory SET quantity = quantity + ?, unit_cost = ? WHERE item_id = ?",
            (qty, unit_cost, item_id),
        )

    def _decrease_inventory(self, item_id: int, qty: int, item) -> None:
        cursor = self._db.execute(
            "UPDATE inventory SET quantity = quantity - ? WHERE item_id = ? AND quantity >= ?",
            (qty, item_id, qty),
        )
        if cursor.rowcount != 1:
            raise InsufficientStockError(item["item_name"], item["quantity"], qty, item["unit"])

    def _log_transaction(self, item_id, user_id, kind, qty, when, source_type, source_id, remarks) -> int:
        return self._db.execute(
            """INSERT INTO transactions(item_id, user_id, transaction_type, quantity,
                   transaction_date, source_type, source_id, remarks)
               VALUES(?,?,?,?,?,?,?,?)""",
            (item_id, user_id, kind, qty, when, source_type, source_id, remarks),
        ).lastrowid
