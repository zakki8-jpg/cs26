"""Reusable input validation helpers.

All validators either return a clean, correctly typed value or raise
``ValidationError`` with a message that can be shown to the user as-is.
Keeping them in one place means the GUI and the service layer apply
exactly the same rules.
"""
from __future__ import annotations

import math
import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from .errors import ValidationError

# Sensible upper bounds. They also keep every number far below SQLite's
# 64-bit INTEGER limit (the "int too large" OverflowError seen in the
# classmates' reference project).
MAX_QUANTITY = 1_000_000          # per entry / per item field
MAX_STOCK_LEVEL = 10_000_000      # total on-hand quantity of one item
MAX_MONEY = 1_000_000.00

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
_PHONE_RE = re.compile(r"^[0-9+\-()\s]+$")


class Validator:
    """Namespace of static validation methods."""

    @staticmethod
    def clean_text(value, label: str, *, required: bool = True, max_len: int = 100) -> str:
        text = "" if value is None else str(value).strip()
        if not text:
            if required:
                raise ValidationError(f"{label} is required.")
            return ""
        if len(text) > max_len:
            raise ValidationError(f"{label} must not be longer than {max_len} characters.")
        return text

    @staticmethod
    def parse_int(value, label: str, *, min_value: int = 0, max_value: int = MAX_QUANTITY) -> int:
        if isinstance(value, bool):
            raise ValidationError(f"{label} must be a whole number.")
        if isinstance(value, int):
            number = value
        elif isinstance(value, float):
            if not math.isfinite(value) or value != int(value):
                raise ValidationError(f"{label} must be a whole number.")
            number = int(value)
        else:
            text = str(value).strip().replace(",", "") if value is not None else ""
            if not text:
                raise ValidationError(f"{label} is required.")
            if not re.fullmatch(r"[+-]?\d+", text):
                raise ValidationError(f"{label} must be a whole number.")
            number = int(text)
        if number < min_value:
            raise ValidationError(f"{label} must be at least {min_value:,}.")
        if number > max_value:
            raise ValidationError(f"{label} is too large (maximum is {max_value:,}).")
        return number

    @staticmethod
    def parse_money(value, label: str, *, allow_zero: bool = True, max_value: float = MAX_MONEY) -> float:
        if isinstance(value, bool):
            raise ValidationError(f"{label} must be a valid amount.")
        text = "" if value is None else str(value).strip().replace(",", "").replace("₱", "")
        if not text:
            raise ValidationError(f"{label} is required.")
        try:
            amount = Decimal(text)
        except InvalidOperation:
            raise ValidationError(f"{label} must be a valid amount (for example 125.50).") from None
        if not amount.is_finite():
            raise ValidationError(f"{label} must be a valid amount (for example 125.50).")
        if amount < 0:
            raise ValidationError(f"{label} cannot be negative.")
        if amount == 0 and not allow_zero:
            raise ValidationError(f"{label} must be greater than zero.")
        if amount > Decimal(str(max_value)):
            raise ValidationError(f"{label} is too large (maximum is {max_value:,.2f}).")
        return float(amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    @staticmethod
    def parse_date(value, label: str = "Date") -> str:
        """Validate a date (not in the future) and return ``YYYY-MM-DD HH:MM:SS``.

        The chosen calendar date is combined with the current clock time so
        the history shows when the entry was actually recorded.
        """
        if isinstance(value, datetime):
            chosen = value.date()
        elif isinstance(value, date):
            chosen = value
        else:
            text = "" if value is None else str(value).strip()
            if not text:
                raise ValidationError(f"{label} is required.")
            try:
                chosen = datetime.strptime(text[:10], "%Y-%m-%d").date()
            except ValueError:
                raise ValidationError(f"{label} must be a valid date (YYYY-MM-DD).") from None
        if chosen > date.today():
            raise ValidationError(f"{label} cannot be in the future.")
        return f"{chosen.isoformat()} {datetime.now():%H:%M:%S}"

    @staticmethod
    def optional_email(value) -> str:
        text = Validator.clean_text(value, "Email", required=False, max_len=120)
        if text and not _EMAIL_RE.match(text):
            raise ValidationError("Email address is not valid (example: name@example.com).")
        return text

    @staticmethod
    def optional_phone(value) -> str:
        text = Validator.clean_text(value, "Contact number", required=False, max_len=20)
        if text:
            digits = sum(ch.isdigit() for ch in text)
            if not _PHONE_RE.match(text) or digits < 7:
                raise ValidationError(
                    "Contact number may only contain digits, spaces, + - ( ) and needs at least 7 digits."
                )
        return text
