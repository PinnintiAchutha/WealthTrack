"""Reusable field and business validators for WealthTrack."""

from decimal import Decimal

from django.core.exceptions import ValidationError

SUPPORTED_CURRENCIES = {
    "USD", "EUR", "GBP", "INR", "JPY", "CAD", "AUD", "CHF", "SGD", "AED"
}


def validate_positive_decimal(value: Decimal) -> None:
    """Ensure a monetary value is strictly greater than zero."""
    if value is None or value <= Decimal("0.00"):
        raise ValidationError("Amount must be greater than zero.")


def validate_non_negative_decimal(value: Decimal) -> None:
    """Ensure a monetary value is zero or positive."""
    if value is None or value < Decimal("0.00"):
        raise ValidationError("Amount cannot be negative.")


def validate_percentage(value: Decimal) -> None:
    """Ensure a percentage value is between 0 and 100 inclusive."""
    if value is None or value < Decimal("0.00") or value > Decimal("100.00"):
        raise ValidationError("Percentage must be between 0 and 100.")


def validate_currency_code(value: str) -> None:
    """Ensure currency code is a supported 3-letter ISO code."""
    if not value or value.upper() not in SUPPORTED_CURRENCIES:
        raise ValidationError(
            f"Unsupported currency '{value}'. Supported: {', '.join(sorted(SUPPORTED_CURRENCIES))}."
        )


def sanitize_csv_cell(value: str) -> str:
    """Prevent CSV formula injection by prefixing dangerous leading characters."""
    if not isinstance(value, str):
        return str(value)
    if value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{value}"
    return value
