"""Business logic for budget utilization, overspending detection, and comparison."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.utils import timezone

from core.utils import (
    get_month_bounds,
    get_week_bounds,
    get_year_bounds,
    quantize_money,
)
from transactions.models import Transaction

from .models import Budget, BudgetAlert


class BudgetService:
    """Service layer for budget calculations, alerts, and comparison reports."""

    @staticmethod
    def resolve_period_bounds(budget: Budget, reference_date: date | None = None) -> tuple[date, date]:
        """Determine the active [start, end] date window for a budget."""
        ref = reference_date or timezone.localdate()
        if budget.period_type == Budget.PeriodType.WEEKLY:
            return get_week_bounds(ref)
        if budget.period_type == Budget.PeriodType.YEARLY:
            return get_year_bounds(ref.year)
        if budget.period_type == Budget.PeriodType.CUSTOM and budget.end_date:
            return budget.start_date, budget.end_date
        return get_month_bounds(ref)

    @staticmethod
    def calculate_budget_status(budget: Budget, reference_date: date | None = None) -> dict[str, Any]:
        """Compute spent amount, remaining balance, utilization %, and overspending flag."""
        start, end = BudgetService.resolve_period_bounds(budget, reference_date)
        qs = Transaction.objects.filter(
            user=budget.user,
            transaction_type=Transaction.TransactionType.EXPENSE,
            transaction_date__gte=start,
            transaction_date__lte=end,
        )
        if budget.category_id:
            qs = qs.filter(expense_category_id=budget.category_id)

        spent = quantize_money(qs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00"))
        remaining = quantize_money(budget.limit_amount - spent)
        utilization_pct = (
            quantize_money((spent / budget.limit_amount) * Decimal("100.00"))
            if budget.limit_amount > Decimal("0.00")
            else Decimal("0.00")
        )
        is_overspent = spent > budget.limit_amount
        is_warning = not is_overspent and utilization_pct >= Decimal(budget.alert_threshold_pct)

        return {
            "budget": budget,
            "period_start": start,
            "period_end": end,
            "limit_amount": budget.limit_amount,
            "spent_amount": spent,
            "remaining_amount": remaining,
            "utilization_pct": utilization_pct,
            "capped_pct": min(float(utilization_pct), 100.0),
            "is_overspent": is_overspent,
            "is_warning": is_warning,
            "status": "exceeded" if is_overspent else ("warning" if is_warning else "healthy"),
        }

    @staticmethod
    def get_user_budgets_status(user, reference_date: date | None = None) -> list[dict[str, Any]]:
        """Return status dictionaries for all active budgets of a user."""
        budgets = Budget.objects.filter(user=user, is_active=True).select_related("category")
        return [BudgetService.calculate_budget_status(b, reference_date) for b in budgets]

    @staticmethod
    def evaluate_budget_alerts(user, reference_date: date | None = None) -> list[BudgetAlert]:
        """Evaluate active budgets and create alerts when thresholds or limits are breached."""
        created_alerts: list[BudgetAlert] = []
        for status_item in BudgetService.get_user_budgets_status(user, reference_date):
            budget: Budget = status_item["budget"]
            if status_item["is_overspent"]:
                level = BudgetAlert.AlertLevel.EXCEEDED
                msg = (
                    f"Budget '{budget.name}' exceeded: spent {status_item['spent_amount']} "
                    f"of {budget.limit_amount} ({status_item['utilization_pct']}%)."
                )
            elif status_item["is_warning"]:
                level = BudgetAlert.AlertLevel.WARNING
                msg = (
                    f"Budget '{budget.name}' reached {status_item['utilization_pct']}% "
                    f"of {budget.limit_amount}."
                )
            else:
                continue

            recent_exists = BudgetAlert.objects.filter(
                user=user,
                budget=budget,
                level=level,
                is_acknowledged=False,
            ).exists()
            if not recent_exists:
                alert = BudgetAlert.objects.create(
                    user=user,
                    budget=budget,
                    level=level,
                    utilization_pct=status_item["utilization_pct"],
                    spent_amount=status_item["spent_amount"],
                    limit_amount=budget.limit_amount,
                    message=msg,
                )
                created_alerts.append(alert)
        return created_alerts

    @staticmethod
    def get_budget_comparison_report(user) -> dict[str, Any]:
        """Compare total budgeted vs actual spent across all active budgets."""
        statuses = BudgetService.get_user_budgets_status(user)
        total_limit = sum((s["limit_amount"] for s in statuses), Decimal("0.00"))
        total_spent = sum((s["spent_amount"] for s in statuses), Decimal("0.00"))
        overspent_count = sum(1 for s in statuses if s["is_overspent"])
        return {
            "budget_count": len(statuses),
            "total_limit": quantize_money(total_limit),
            "total_spent": quantize_money(total_spent),
            "total_remaining": quantize_money(total_limit - total_spent),
            "overspent_count": overspent_count,
            "items": statuses,
        }
