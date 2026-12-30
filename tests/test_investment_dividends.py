"""Tests for DividendTrackerService."""

from decimal import Decimal

import pytest

from investments.dividends import DividendTrackerService
from investments.models import Investment, InvestmentTransaction
from investments.services import InvestmentService


@pytest.mark.integration
def test_dividend_yield_on_cost(standard_user):
    inv = Investment.objects.create(user=standard_user, name="Dividend ETF", asset_class=Investment.AssetClass.ETF)
    InvestmentService.record_transaction(
        standard_user, inv, InvestmentTransaction.ActionType.BUY, Decimal("10"), Decimal("100.00")
    )
    InvestmentService.record_transaction(
        standard_user, inv, InvestmentTransaction.ActionType.DIVIDEND, Decimal("1"), Decimal("50.00")
    )
    summary = DividendTrackerService.get_income_summary(standard_user)
    assert summary["total_dividend_and_interest"] == Decimal("50.00")
    assert summary["holdings"][0]["yield_on_cost_pct"] == Decimal("5.00")
