"""Tests for SeasonalityAnalyzer."""

from datetime import date
from decimal import Decimal

import pytest

from analytics.seasonality import SeasonalityAnalyzer
from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_seasonal_index_identifies_peak_month(standard_user, checking_account):
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("200.00"), "Jan Spend", date(2026, 1, 10)
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("600.00"), "Dec Holiday", date(2026, 12, 20)
    )
    res = SeasonalityAnalyzer.compute_seasonal_index(standard_user, year=2026)
    assert res["peak_month"] == "Dec"
    assert res["peak_index"] == 1.5
