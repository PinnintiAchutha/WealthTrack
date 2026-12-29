"""Tests for OfflineTaxEstimator."""

from decimal import Decimal

import pytest

from core.tax_engine import OfflineTaxEstimator


@pytest.mark.unit
@pytest.mark.parametrize("regime,gross,expected_zero_tax", [
    ("US_SINGLE", Decimal("10000.00"), True),
    ("US_SINGLE", Decimal("85000.00"), False),
    ("US_MARRIED", Decimal("25000.00"), True),
    ("IN_NEW_REGIME", Decimal("1500000.00"), False),
    ("UK_STANDARD", Decimal("60000.00"), False),
])
def test_progressive_income_tax_estimates(regime, gross, expected_zero_tax):
    res = OfflineTaxEstimator.estimate_income_tax(gross, regime=regime)
    assert res["is_estimate"] is True
    if expected_zero_tax:
        assert res["estimated_tax"] == Decimal("0.00")
    else:
        assert res["estimated_tax"] > Decimal("0.00")
        assert res["net_after_tax"] < gross


@pytest.mark.unit
def test_capital_gains_short_vs_long_term():
    st = OfflineTaxEstimator.estimate_capital_gains_tax(Decimal("1000.00"), Decimal("2000.00"), 180)
    lt = OfflineTaxEstimator.estimate_capital_gains_tax(Decimal("1000.00"), Decimal("2000.00"), 400)
    assert st["term"] == "short_term"
    assert lt["term"] == "long_term"
    assert lt["estimated_tax"] < st["estimated_tax"]

    loss = OfflineTaxEstimator.estimate_capital_gains_tax(Decimal("2000.00"), Decimal("1500.00"), 100)
    assert loss["estimated_tax"] == Decimal("0.00")
