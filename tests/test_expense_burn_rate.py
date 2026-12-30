"""Tests for ExpenseBurnRateService."""

from datetime import date
from decimal import Decimal

import pytest

from expenses.burn_rate import ExpenseBurnRateService
from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_monthly_burn_rate_projection(standard_user, checking_account):
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("1000.00"), "Mid-month spend", date(2026, 12, 10)
    )
    res = ExpenseBurnRateService.get_monthly_burn_rate(standard_user, target_date=date(2026, 12, 10))
    assert res["daily_burn_rate"] == Decimal("100.00")
    assert res["projected_month_end_spend"] == Decimal("3100.00")
