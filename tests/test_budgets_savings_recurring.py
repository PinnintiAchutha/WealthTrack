"""Tests for Budgets, Savings Goals, and Recurring Transactions."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from budgets.models import Budget, BudgetAlert
from budgets.services import BudgetService
from recurring.models import RecurringExecutionLog, RecurringTransaction
from recurring.services import RecurringService
from savings.models import SavingsGoal
from savings.services import SavingsService
from transactions.models import ExpenseCategory, Transaction
from transactions.services import TransactionService


@pytest.mark.integration
@pytest.mark.parametrize("limit,spent,expected_status", [
    (Decimal("500.00"), Decimal("200.00"), "healthy"),
    (Decimal("500.00"), Decimal("425.00"), "warning"),
    (Decimal("500.00"), Decimal("600.00"), "exceeded"),
])
def test_budget_utilization_and_alerts(
    standard_user, checking_account, seeded_categories, limit, spent, expected_status
):
    cat = ExpenseCategory.objects.filter(name="Groceries").first()
    budget = Budget.objects.create(
        user=standard_user, name="Groceries", category=cat, limit_amount=limit, alert_threshold_pct=80
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        spent, "Grocery Spend", timezone.localdate(), expense_category=cat
    )
    status_data = BudgetService.calculate_budget_status(budget)
    assert status_data["status"] == expected_status

    alerts = BudgetService.evaluate_budget_alerts(standard_user)
    if expected_status in {"warning", "exceeded"}:
        assert len(alerts) == 1
        assert BudgetAlert.objects.filter(budget=budget).exists()
    else:
        assert len(alerts) == 0


@pytest.mark.integration
def test_savings_goal_contribution_and_completion(standard_user):
    goal = SavingsGoal.objects.create(
        user=standard_user,
        name="Emergency Fund",
        goal_type=SavingsGoal.GoalType.EMERGENCY_FUND,
        target_amount=Decimal("1000.00"),
        current_amount=Decimal("400.00"),
    )
    assert goal.progress_pct == Decimal("40.00")

    SavingsService.add_contribution(standard_user, goal, Decimal("600.00"), notes="Bonus")
    goal.refresh_from_db()
    assert goal.current_amount == Decimal("1000.00")
    assert goal.status == SavingsGoal.Status.COMPLETED
    assert goal.progress_pct == Decimal("100.00")


@pytest.mark.integration
def test_emergency_fund_target_calculation(standard_user, checking_account, seeded_categories):
    cat = ExpenseCategory.objects.filter(name="Housing & Rent").first()
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("2000.00"), "Rent", date(2026, 12, 1), expense_category=cat
    )
    ef = SavingsService.calculate_emergency_fund_target(standard_user, months_coverage=6)
    assert ef["recommended_target"] == Decimal("12000.00")


@pytest.mark.unit
@pytest.mark.parametrize("freq,start,expected", [
    (RecurringTransaction.Frequency.WEEKLY, date(2026, 1, 1), date(2026, 1, 8)),
    (RecurringTransaction.Frequency.BIWEEKLY, date(2026, 1, 1), date(2026, 1, 15)),
    (RecurringTransaction.Frequency.MONTHLY, date(2026, 1, 15), date(2026, 2, 15)),
    (RecurringTransaction.Frequency.QUARTERLY, date(2026, 1, 1), date(2026, 4, 1)),
    (RecurringTransaction.Frequency.YEARLY, date(2026, 1, 1), date(2027, 1, 1)),
])
def test_recurring_next_run_date_calculation(freq, start, expected):
    assert RecurringService.compute_next_run_date(start, freq) == expected


@pytest.mark.integration
def test_execute_due_recurring_transactions(standard_user, checking_account, seeded_categories):
    cat = ExpenseCategory.objects.filter(name="Subscriptions").first()
    today = timezone.localdate()
    item = RecurringTransaction.objects.create(
        user=standard_user,
        account=checking_account,
        title="Cloud Backup",
        transaction_type=Transaction.TransactionType.EXPENSE,
        amount=Decimal("20.00"),
        frequency=RecurringTransaction.Frequency.MONTHLY,
        expense_category=cat,
        start_date=today,
        next_run_date=today,
        is_subscription=True,
    )
    executed = RecurringService.execute_due_transactions(user=standard_user, as_of=today)
    assert executed == 1
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("4980.00")
    assert RecurringExecutionLog.objects.filter(recurring=item).count() == 1

    sub_summary = RecurringService.get_subscription_summary(standard_user)
    assert sub_summary["subscription_count"] == 1
    assert sub_summary["monthly_equivalent_cost"] == Decimal("20.00")


@pytest.mark.integration
@pytest.mark.parametrize("url_name", ["budgets:list", "savings:list", "recurring:list"])
def test_planning_pages_render_200(web_client, url_name):
    resp = web_client.get(reverse(url_name))
    assert resp.status_code == 200
