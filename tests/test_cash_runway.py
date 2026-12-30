"""Tests for CashRunwayEstimator."""

from decimal import Decimal

import pytest

from forecasting.runway import CashRunwayEstimator


@pytest.mark.unit
def test_cash_runway_scenarios():
    res = CashRunwayEstimator.estimate_runway(
        liquid_cash=Decimal("12000.00"),
        monthly_essential_expenses=Decimal("2000.00"),
        monthly_discretionary_expenses=Decimal("1000.00"),
        monthly_income=Decimal("4000.00"),
    )
    assert res["is_estimate"] is True
    assert res["full_spend_zero_income_months"] == 4.0
    assert res["austere_zero_income_months"] == 6.0
    assert res["half_income_stress_months"] == 12.0
