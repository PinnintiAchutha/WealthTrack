"""Tests for FinancialRatiosEngine."""

from decimal import Decimal

import pytest

from core.financial_ratios import FinancialRatiosEngine


@pytest.mark.unit
def test_financial_ratios_healthy_profile():
    res = FinancialRatiosEngine.evaluate_all(
        liquid_assets=Decimal("24000.00"),
        total_assets=Decimal("100000.00"),
        total_liabilities=Decimal("20000.00"),
        portfolio_value=Decimal("50000.00"),
        monthly_income=Decimal("8000.00"),
        monthly_expenses=Decimal("4000.00"),
        monthly_debt_payments=Decimal("800.00"),
    )
    assert res["liquidity_months"]["value"] == Decimal("6.00")
    assert res["liquidity_months"]["status"] == "healthy"
    assert res["debt_to_asset_pct"]["value"] == Decimal("20.00")
    assert res["debt_service_pct"]["value"] == Decimal("10.00")
    assert res["savings_rate_pct"]["value"] == Decimal("50.00")
    assert res["investment_to_net_worth_pct"]["status"] == "healthy"


@pytest.mark.unit
def test_financial_ratios_zero_denominators():
    assert FinancialRatiosEngine.liquidity_ratio(Decimal("1000"), Decimal("0")) == Decimal("0.00")
    assert FinancialRatiosEngine.debt_to_asset_ratio(Decimal("500"), Decimal("0")) == Decimal("100.00")
    assert FinancialRatiosEngine.debt_service_ratio(Decimal("200"), Decimal("0")) == Decimal("0.00")
    assert FinancialRatiosEngine.investment_to_net_worth_ratio(Decimal("500"), Decimal("-100")) == Decimal("0.00")
