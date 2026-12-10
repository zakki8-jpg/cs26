"""Read-only services: dashboard statistics and transaction history."""
from __future__ import annotations

from .base import BaseService


class DashboardService(BaseService):
    def stats(self) -> dict:
        """Every number comes straight from the SQLite database."""
        scalar = self._db.fetch_value
        return {
            "total_items": scalar("SELECT COUNT(*) FROM inventory"),
            "total_quantity": scalar("SELECT COALESCE(SUM(quantity),0) FROM inventory"),
            "low_stock": scalar("SELECT COUNT(*) FROM inventory WHERE quantity <= reorder_level"),
            "total_suppliers": scalar("SELECT COUNT(*) FROM suppliers"),
            "stock_in_count": scalar("SELECT COUNT(*) FROM transactions WHERE transaction_type='STOCK IN'"),
            "stock_out_count": scalar("SELECT COUNT(*) FROM transactions WHERE transaction_type='STOCK OUT'"),
        }

    def list_all(self):
        """Low-stock alert rows (quantity at or below the reorder level)."""
        return self._db.fetch_all(
            """SELECT item_name, quantity, unit, reorder_level
               FROM inventory WHERE quantity <= reorder_level
               ORDER BY quantity ASC, item_name COLLATE NOCASE"""
        )


class TransactionService(BaseService):
    FILTERS = {"All": None, "Stock In": "STOCK IN", "Stock Out": "STOCK OUT"}

    def list_all(self, type_filter: str | None = None, search: str = ""):
        sql = """SELECT t.transaction_id, i.item_name, t.transaction_type, t.quantity,
                        t.transaction_date, COALESCE(t.remarks,'') AS remarks,
                        CASE t.source_type
                            WHEN 'PURCHASE'        THEN 'Purchase #' || t.source_id
                            WHEN 'STOCK ISSUE'     THEN 'Issue #' || t.source_id
                            WHEN 'OPENING BALANCE' THEN 'Opening balance'
                            ELSE COALESCE(t.source_type, '') END AS reference,
                        i.unit
                 FROM transactions t JOIN inventory i ON i.item_id = t.item_id
                 WHERE (? IS NULL OR t.transaction_type = ?)
                   AND (i.item_name LIKE ? OR COALESCE(t.remarks,'') LIKE ?)
                 ORDER BY t.transaction_id DESC"""
        term = f"%{(search or '').strip()}%"
        return self._db.fetch_all(sql, (type_filter, type_filter, term, term))
