"""Abstract base for every page shown in the main window."""
from __future__ import annotations

import sqlite3

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget

from ...core.errors import (
    BusinessRuleError, CleanStockError, DuplicateError, InsufficientStockError, NotFoundError, ValidationError,
)
from ...services import ServiceHub
from ..notifier import Notifier

_ERROR_TITLES = [
    (ValidationError, "Please check your input"),
    (DuplicateError, "Duplicate record"),
    (InsufficientStockError, "Insufficient stock"),
    (NotFoundError, "Record not found"),
    (BusinessRuleError, "Action not allowed"),
]


class BasePage(QWidget):
    """Parent class of all pages.

    Subclasses *must* override :meth:`refresh`; the main window calls it on
    every page after any change (polymorphism). Pages announce changes with
    the ``data_changed`` signal instead of knowing about each other.
    """
    page_title = "Page"
    page_subtitle = ""
    nav_icon = "dashboard"

    data_changed = pyqtSignal()

    def __init__(self, services: ServiceHub, notifier: Notifier, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("page")
        self.services = services
        self.notify = notifier

    # -- to be overridden ---------------------------------------------------
    def refresh(self) -> None:
        raise NotImplementedError("Pages must implement refresh().")

    def on_show(self) -> None:
        """Called when the user navigates to this page."""
        self.refresh()

    # -- shared helpers ---------------------------------------------------------
    def run(self, action, *args, success=None, **kwargs):
        """Run a service call with uniform error handling.

        Returns ``(ok, result)``. Expected problems (validation, duplicates,
        business rules) are shown as warnings; unexpected database errors are
        shown as errors. Nothing is ever swallowed silently.
        """
        try:
            result = action(*args, **kwargs)
        except CleanStockError as exc:
            title = next((t for cls, t in _ERROR_TITLES if isinstance(exc, cls)), "Cannot complete action")
            self.notify.warning(title, str(exc))
            return False, None
        except sqlite3.Error as exc:
            self.notify.error("Database error", f"The database reported a problem:\n{exc}")
            return False, None
        if success:
            self.notify.success(success(result) if callable(success) else success)
        return True, result
