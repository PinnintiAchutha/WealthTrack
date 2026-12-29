"""Tests for CreditUtilizationService."""

from decimal import Decimal

import pytest

from accounts.credit_analytics import CreditUtilizationService
from accounts.models import Account
from accounts.services import AccountService


@pytest.mark.integration
def test_credit_utilization_bands_and_paydown(standard_user):
    AccountService.create_account(
        standard_user,
        name="Gold Card",
        account_type=Account.AccountType.CREDIT_CARD,
        balance=Decimal("-6000.00"),
        credit_limit=Decimal("10000.00"),
    )
    summary = CreditUtilizationService.get_user_credit_summary(standard_user)
    assert summary["card_count"] == 1
    assert summary["aggregate_utilization_pct"] == Decimal("60.00")
    card = summary["cards"][0]
    assert card["band"] == "high_risk"
    assert card["paydown_to_30_pct"] == Decimal("3000.00")
    assert card["paydown_to_10_pct"] == Decimal("5000.00")
