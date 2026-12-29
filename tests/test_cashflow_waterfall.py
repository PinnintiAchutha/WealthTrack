"""Tests for CashFlowWaterfallService."""

from datetime import date
from decimal import Decimal

import pytest

from dashboard.waterfall import CashFlowWaterfallService
from transactions.models import ExpenseCategory, IncomeCategory, Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_monthly_cashflow_waterfall(standard_user, checking_account, seeded_categories):
    sal = IncomeCategory.objects.filter(name="Salary").first()
    rent = ExpenseCategory.objects.filter(name="Housing & Rent").first()
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.INCOME,
        Decimal("5000.00"), "Salary", date(2026, 12, 1), income_category=sal
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("1500.00"), "Rent", date(2026, 12, 2), expense_category=rent
    )
    wf = CashFlowWaterfallService.get_monthly_waterfall(standard_user, year=2026, month=12)
    assert len(wf["steps"]) == 6
    assert wf["steps"][0]["amount"] == Decimal("5000.00")
    assert wf["steps"][-1]["amount"] == Decimal("3500.00")
