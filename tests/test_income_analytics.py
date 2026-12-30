"""Tests for IncomeAnalyticsService."""

from datetime import date
from decimal import Decimal

import pytest

from income.analytics import IncomeAnalyticsService
from transactions.models import IncomeCategory, Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_income_stability_and_diversification(standard_user, checking_account, seeded_categories):
    sal = IncomeCategory.objects.filter(name="Salary").first()
    free = IncomeCategory.objects.filter(name="Freelance").first()
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.INCOME,
        Decimal("4000.00"), "Jan Sal", date(2026, 1, 1), income_category=sal
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.INCOME,
        Decimal("4000.00"), "Feb Sal", date(2026, 2, 1), income_category=sal
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.INCOME,
        Decimal("2000.00"), "Consulting", date(2026, 2, 15), income_category=free
    )
    stab = IncomeAnalyticsService.analyze_stability(standard_user, year=2026)
    assert stab["active_months"] == 2
    assert stab["stability_score"] > 50.0

    div = IncomeAnalyticsService.analyze_diversification(standard_user, year=2026)
    assert div["stream_count"] == 2
    assert div["hhi"] < 1.0
