"""Unit tests for core utilities, validators, exceptions, and permissions."""

from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from core.exceptions import InsufficientFundsError, WealthTrackError
from core.utils import (
    calculate_percentage_change,
    format_currency,
    get_month_bounds,
    get_week_bounds,
    get_year_bounds,
    quantize_money,
)
from core.validators import (
    SUPPORTED_CURRENCIES,
    sanitize_csv_cell,
    validate_currency_code,
    validate_non_negative_decimal,
    validate_percentage,
    validate_positive_decimal,
)


@pytest.mark.unit
@pytest.mark.parametrize("raw,expected", [
    ("10.125", Decimal("10.13")),
    ("10.124", Decimal("10.12")),
    (0, Decimal("0.00")),
    (99.9, Decimal("99.90")),
    ("-5.555", Decimal("-5.56")),
])
def test_quantize_money(raw, expected):
    assert quantize_money(raw) == expected


@pytest.mark.unit
@pytest.mark.parametrize("amount,currency,expected", [
    (Decimal("1234.50"), "USD", "$1,234.50"),
    (Decimal("-50.00"), "USD", "-$50.00"),
    (Decimal("500.00"), "EUR", "€500.00"),
    (Decimal("1000.00"), "GBP", "£1,000.00"),
    (Decimal("2500.00"), "INR", "₹2,500.00"),
    (Decimal("100.00"), "JPY", "¥100.00"),
])
def test_format_currency(amount, currency, expected):
    assert format_currency(amount, currency) == expected


@pytest.mark.unit
@pytest.mark.parametrize("ref,exp_start,exp_end", [
    (date(2026, 2, 15), date(2026, 2, 1), date(2026, 2, 28)),
    (date(2024, 2, 10), date(2024, 2, 1), date(2024, 2, 29)),
    (date(2026, 12, 31), date(2026, 12, 1), date(2026, 12, 31)),
    (date(2026, 1, 1), date(2026, 1, 1), date(2026, 1, 31)),
])
def test_get_month_bounds(ref, exp_start, exp_end):
    assert get_month_bounds(ref) == (exp_start, exp_end)


@pytest.mark.unit
def test_get_week_bounds():
    start, end = get_week_bounds(date(2026, 12, 30))  # Wednesday
    assert start.weekday() == 0
    assert end.weekday() == 6
    assert (end - start).days == 6


@pytest.mark.unit
def test_get_year_bounds():
    assert get_year_bounds(2026) == (date(2026, 1, 1), date(2026, 12, 31))


@pytest.mark.unit
@pytest.mark.parametrize("cur,prev,expected", [
    (Decimal("150.00"), Decimal("100.00"), Decimal("50.00")),
    (Decimal("50.00"), Decimal("100.00"), Decimal("-50.00")),
    (Decimal("100.00"), Decimal("0.00"), Decimal("100.00")),
    (Decimal("0.00"), Decimal("0.00"), Decimal("0.00")),
])
def test_calculate_percentage_change(cur, prev, expected):
    assert calculate_percentage_change(cur, prev) == expected


@pytest.mark.unit
@pytest.mark.parametrize("val", [Decimal("0.01"), Decimal("1000.00")])
def test_validate_positive_decimal_valid(val):
    validate_positive_decimal(val)


@pytest.mark.unit
@pytest.mark.parametrize("val", [Decimal("0.00"), Decimal("-1.00"), None])
def test_validate_positive_decimal_invalid(val):
    with pytest.raises(ValidationError):
        validate_positive_decimal(val)


@pytest.mark.unit
@pytest.mark.parametrize("val", [Decimal("0.00"), Decimal("50.00"), Decimal("100.00")])
def test_validate_percentage_valid(val):
    validate_percentage(val)


@pytest.mark.unit
@pytest.mark.parametrize("val", [Decimal("-0.01"), Decimal("100.01"), None])
def test_validate_percentage_invalid(val):
    with pytest.raises(ValidationError):
        validate_percentage(val)


@pytest.mark.unit
@pytest.mark.parametrize("code", sorted(SUPPORTED_CURRENCIES))
def test_validate_currency_code_valid(code):
    validate_currency_code(code)


@pytest.mark.unit
@pytest.mark.parametrize("code", ["", "XYZ", "BTC", "INVALID"])
def test_validate_currency_code_invalid(code):
    with pytest.raises(ValidationError):
        validate_currency_code(code)


@pytest.mark.unit
@pytest.mark.parametrize("raw,expected", [
    ("=SUM(A1:A2)", "'=SUM(A1:A2)"),
    ("+1234", "'+1234"),
    ("-cmd", "'-cmd"),
    ("@evil", "'@evil"),
    ("Normal Text", "Normal Text"),
])
def test_sanitize_csv_cell(raw, expected):
    assert sanitize_csv_cell(raw) == expected


@pytest.mark.unit
def test_custom_exceptions():
    err = InsufficientFundsError()
    assert isinstance(err, WealthTrackError)
    assert "Insufficient funds" in str(err)


@pytest.mark.unit
def test_non_negative_validator():
    validate_non_negative_decimal(Decimal("0.00"))
    with pytest.raises(ValidationError):
        validate_non_negative_decimal(Decimal("-0.01"))
