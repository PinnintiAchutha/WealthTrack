"""Tests for FinancialDigestService."""

from decimal import Decimal

import pytest
from django.utils import timezone

from notifications.digest import FinancialDigestService
from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_build_weekly_digest(standard_user, checking_account):
    today = timezone.localdate()
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.INCOME,
        Decimal("2000.00"), "Pay", today
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("300.00"), "Groceries", today
    )
    digest = FinancialDigestService.build_digest(standard_user, days=7)
    assert digest["income"] == Decimal("2000.00")
    assert digest["expenses"] == Decimal("300.00")
    assert digest["net_cashflow"] == Decimal("1700.00")
    assert len(digest["top_expenses"]) == 1
