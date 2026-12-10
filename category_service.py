"""Category management."""
from __future__ import annotations

from ..core.errors import BusinessRuleError, DuplicateError, NotFoundError
from ..core.validators import Validator
from .base import BaseService


class CategoryService(BaseService):
    def list_all(self):
        return self._db.fetch_all(
            """SELECT c.category_id, c.category_name, COALESCE(c.description,'') AS description,
                      (SELECT COUNT(*) FROM inventory i WHERE i.category_id = c.category_id) AS item_count
               FROM categories c ORDER BY c.category_name COLLATE NOCASE"""
        )

    def _clean(self, name, description):
        return (
            Validator.clean_text(name, "Category name", max_len=60),
            Validator.clean_text(description, "Description", required=False, max_len=200),
        )

    def _assert_unique(self, name: str, exclude_id: int | None = None) -> None:
        row = self._db.fetch_one(
            "SELECT category_id FROM categories WHERE LOWER(category_name)=LOWER(?) AND category_id<>?",
            (name, exclude_id if exclude_id is not None else -1),
        )
        if row:
            raise DuplicateError(f"A category named '{name}' already exists.")

    def create(self, name, description="") -> int:
        name, description = self._clean(name, description)
        self._assert_unique(name)
        return self._db.execute(
            "INSERT INTO categories(category_name, description) VALUES(?,?)", (name, description)
        ).lastrowid

    def update(self, category_id: int, name, description="") -> None:
        name, description = self._clean(name, description)
        if not self._db.fetch_one("SELECT 1 FROM categories WHERE category_id=?", (category_id,)):
            raise NotFoundError("That category no longer exists.")
        self._assert_unique(name, category_id)
        self._db.execute(
            "UPDATE categories SET category_name=?, description=? WHERE category_id=?",
            (name, description, category_id),
        )

    def delete(self, category_id: int) -> None:
        row = self._db.fetch_one(
            "SELECT category_name FROM categories WHERE category_id=?", (category_id,)
        )
        if not row:
            raise NotFoundError("That category no longer exists.")
        in_use = self._db.fetch_value(
            "SELECT COUNT(*) FROM inventory WHERE category_id=?", (category_id,)
        )
        if in_use:
            raise BusinessRuleError(
                f"'{row['category_name']}' is used by {in_use} inventory item(s) and cannot be deleted. "
                "Move or delete those items first."
            )
        self._db.execute("DELETE FROM categories WHERE category_id=?", (category_id,))
