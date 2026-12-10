"""Custom exception hierarchy for CleanStock.

The service layer raises these so the GUI can show a friendly message
without ever needing to know anything about SQLite.
"""


class CleanStockError(Exception):
    """Base class for every expected, user-facing application error."""


class ValidationError(CleanStockError):
    """Raised when user input is empty, malformed or out of range."""


class DuplicateError(CleanStockError):
    """Raised when a record would duplicate an existing unique value."""


class NotFoundError(CleanStockError):
    """Raised when a referenced record does not exist (any more)."""


class BusinessRuleError(CleanStockError):
    """Raised when an operation is not allowed by the shop's rules."""


class InsufficientStockError(BusinessRuleError):
    """Raised when a stock-out asks for more than is available."""

    def __init__(self, item_name: str, available: int, requested: int, unit: str = ""):
        self.item_name = item_name
        self.available = available
        self.requested = requested
        self.unit = unit
        unit_text = f" {unit}" if unit else ""
        super().__init__(
            f"Insufficient stock for '{item_name}'. "
            f"Available: {available:,}{unit_text}, requested: {requested:,}{unit_text}."
        )
