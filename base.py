"""Base class shared by all services."""
from __future__ import annotations

from ..core.database import DatabaseManager


class BaseService:
    """Common behaviour for every service.

    Services hold the *business logic*: they validate input, enforce the
    shop's rules and call ``DatabaseManager``. They know nothing about
    PyQt, so they can be tested without a window.

    Subclasses override :meth:`list_all` (polymorphism) so any service can
    be asked for "everything it manages" in the same way.
    """

    def __init__(self, db: DatabaseManager):
        self._db = db  # protected: only this class and subclasses use it

    def list_all(self):  # pragma: no cover - abstract
        raise NotImplementedError("Subclasses must implement list_all().")

    def _current_user_id(self) -> int:
        """The user recorded against transactions (the seeded administrator)."""
        user_id = self._db.fetch_value("SELECT user_id FROM users WHERE username='admin'")
        if user_id is None:
            user_id = self._db.fetch_value("SELECT MIN(user_id) FROM users")
        return int(user_id)
