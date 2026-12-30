"""Tests for MerchantAnalyticsService."""

from datetime import date
from decimal import Decimal

import pytest

from analytics.merchant_analytics import MerchantAnalyticsService
from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_merchant_insights_concentration(standard_user, checking_account):
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("300.00"), "Order 1", date(2026, 12, 1), merchant="FreshMart"
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("100.00"), "Order 2", date(2026, 12, 5), merchant="Cafe"
    )
    insights = MerchantAnalyticsService.get_merchant_insights(standard_user)
    assert insights["unique_merchants"] == 2
    assert insights["top_merchants"][0]["merchant"] == "FreshMart"
    assert insights["top_merchants"][0]["share_pct"] == Decimal("75.00")
