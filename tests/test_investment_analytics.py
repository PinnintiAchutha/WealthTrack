"""Tests for InvestmentAnalyticsService (CAGR, XIRR, Rebalancing)."""

from datetime import date
from decimal import Decimal

import pytest

from investments.analytics import InvestmentAnalyticsService
from investments.models import Investment


@pytest.mark.unit
def test_cagr_and_xirr():
    cagr = InvestmentAnalyticsService.calculate_cagr(Decimal("10000.00"), Decimal("14641.00"), 4.0)
    assert cagr == Decimal("10.00")

    xirr = InvestmentAnalyticsService.calculate_xirr(
        [
            (date(2025, 1, 1), -1000.0),
            (date(2026, 1, 1), 1100.0),
        ]
    )
    assert xirr is not None
    assert 9.9 <= xirr <= 10.1


@pytest.mark.integration
def test_portfolio_rebalancing_plan(standard_user):
    Investment.objects.create(
        user=standard_user,
        name="Index Fund",
        asset_class=Investment.AssetClass.MUTUAL_FUND,
        quantity=Decimal("10"),
        average_buy_price=Decimal("800"),
        current_manual_price=Decimal("800"),
    )
    Investment.objects.create(
        user=standard_user,
        name="Gold ETF",
        asset_class=Investment.AssetClass.GOLD,
        quantity=Decimal("10"),
        average_buy_price=Decimal("200"),
        current_manual_price=Decimal("200"),
    )

    plan = InvestmentAnalyticsService.compute_rebalancing_plan(
        standard_user,
        {"Mutual Funds": Decimal("60.00"), "Gold": Decimal("40.00")},
    )
    assert plan["total_portfolio_value"] == Decimal("10000.00")
    by_cls = {a["asset_class"]: a for a in plan["actions"]}
    assert by_cls["Mutual Funds"]["action"] == "SELL"
    assert by_cls["Mutual Funds"]["adjustment_amount"] == Decimal("2000.00")
    assert by_cls["Gold"]["action"] == "BUY"
    assert by_cls["Gold"]["adjustment_amount"] == Decimal("2000.00")
