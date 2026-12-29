"""Tests for OfflineCurrencyConverter."""

from decimal import Decimal

import pytest

from core.currency_converter import OfflineCurrencyConverter
from core.exceptions import WealthTrackError


@pytest.mark.unit
@pytest.mark.parametrize("amt,src,dst", [
    (Decimal("100.00"), "USD", "USD"),
    (Decimal("100.00"), "USD", "EUR"),
    (Decimal("100.00"), "EUR", "INR"),
    (Decimal("1000.00"), "GBP", "JPY"),
])
def test_currency_conversion(amt, src, dst):
    conv = OfflineCurrencyConverter()
    result = conv.convert(amt, src, dst)
    assert result > Decimal("0.00")
    if src == dst:
        assert result == amt


@pytest.mark.unit
def test_custom_rate_and_normalization():
    conv = OfflineCurrencyConverter(custom_rates={"EUR": Decimal("0.80")})
    assert conv.convert(Decimal("100.00"), "USD", "EUR") == Decimal("80.00")
    total = conv.normalize_balances([(Decimal("100.00"), "USD"), (Decimal("80.00"), "EUR")], "USD")
    assert total == Decimal("200.00")


@pytest.mark.unit
def test_invalid_currency_or_rate_raises():
    conv = OfflineCurrencyConverter()
    with pytest.raises(WealthTrackError):
        conv.convert(Decimal("10.00"), "ZZZ", "USD")
    with pytest.raises(WealthTrackError):
        OfflineCurrencyConverter(custom_rates={"EUR": Decimal("-1.0")})
