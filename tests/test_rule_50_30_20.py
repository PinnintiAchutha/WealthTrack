"""Tests for Rule503020Analyzer."""

from datetime import date
from decimal import Decimal

import pytest

from budgets.rule_50_30_20 import Rule503020Analyzer
from transactions.models import ExpenseCategory, IncomeCategory, Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_50_30_20_analysis(standard_user, checking_account, seeded_categories):
    sal = IncomeCategory.objects.filter(name="Salary").first()
    rent = ExpenseCategory.objects.filter(name="Housing & Rent").first()  # is_essential=True
    dining = ExpenseCategory.objects.filter(name="Dining Out").first()  # is_essential=False

    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.INCOME,
        Decimal("10000.00"), "Salary", date(2026, 12, 1), income_category=sal
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("4500.00"), "Rent", date(2026, 12, 2), expense_category=rent
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("2500.00"), "Dining", date(2026, 12, 3), expense_category=dining
    )

    res = Rule503020Analyzer.analyze_month(standard_user, year=2026, month=12)
    assert res["needs"]["pct"] == Decimal("45.00")
    assert res["wants"]["pct"] == Decimal("25.00")
    assert res["savings"]["pct"] == Decimal("30.00")
