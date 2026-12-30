"""Tests for BudgetRolloverService."""

from datetime import date
from decimal import Decimal

import pytest

from budgets.models import Budget
from budgets.rollover import BudgetRolloverService
from transactions.models import ExpenseCategory, Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_budget_rollover_carries_previous_surplus(standard_user, checking_account, seeded_categories):
    cat = ExpenseCategory.objects.filter(name="Groceries").first()
    budget = Budget.objects.create(
        user=standard_user, name="Groceries Rollover", category=cat,
        limit_amount=Decimal("500.00"), rollover_enabled=True,
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("350.00"), "Nov Groceries", date(2026, 11, 15), expense_category=cat
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("200.00"), "Dec Groceries", date(2026, 12, 10), expense_category=cat
    )
    res = BudgetRolloverService.get_effective_budget_with_rollover(budget, target_date=date(2026, 12, 20))
    assert res["rollover_carry_forward"] == Decimal("150.00")
    assert res["effective_limit"] == Decimal("650.00")
    assert res["effective_remaining"] == Decimal("450.00")
