"""Business logic for savings goals, emergency fund planning, and contributions."""

import math
from datetime import date
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from core.utils import quantize_money
from transactions.models import Transaction

from .models import SavingsContribution, SavingsGoal


class SavingsService:
    """Service layer for savings goals and emergency fund calculations."""

    @staticmethod
    @transaction.atomic
    def add_contribution(
        user,
        goal: SavingsGoal,
        amount: Decimal,
        contribution_date: date | None = None,
        notes: str = "",
    ) -> SavingsContribution:
        """Record a contribution and update goal progress and completion status."""
        amt = quantize_money(amount)
        contrib = SavingsContribution.objects.create(
            user=user,
            goal=goal,
            amount=amt,
            contribution_date=contribution_date or timezone.localdate(),
            notes=notes,
        )
        goal.current_amount = quantize_money(goal.current_amount + amt)
        if goal.current_amount >= goal.target_amount:
            goal.status = SavingsGoal.Status.COMPLETED
        goal.save(update_fields=["current_amount", "status", "updated_at"])
        return contrib

    @staticmethod
    def calculate_emergency_fund_target(user, months_coverage: int = 6) -> dict[str, Any]:
        """Recommend an emergency fund target based on average monthly essential expenses."""
        recent_expenses = (
            Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.EXPENSE,
            )
            .aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        # Estimate monthly baseline using up to 3-month rolling average or fallback
        distinct_months = max(
            1,
            Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.EXPENSE,
            )
            .dates("transaction_date", "month")
            .count(),
        )
        avg_monthly_expense = quantize_money(recent_expenses / Decimal(distinct_months))
        recommended_target = quantize_money(avg_monthly_expense * Decimal(months_coverage))

        existing_ef = (
            SavingsGoal.objects.filter(
                user=user,
                goal_type=SavingsGoal.GoalType.EMERGENCY_FUND,
            ).aggregate(total=Sum("current_amount"))["total"]
            or Decimal("0.00")
        )
        coverage_months = (
            float(existing_ef / avg_monthly_expense) if avg_monthly_expense > Decimal("0.00") else 0.0
        )
        return {
            "avg_monthly_expense": avg_monthly_expense,
            "months_target": months_coverage,
            "recommended_target": recommended_target,
            "current_emergency_savings": quantize_money(existing_ef),
            "current_coverage_months": round(coverage_months, 1),
        }

    @staticmethod
    def calculate_required_monthly_contribution(goal: SavingsGoal) -> Decimal:
        """Compute required monthly contribution to hit target_date."""
        if not goal.target_date or goal.remaining_amount <= Decimal("0.00"):
            return Decimal("0.00")
        today = timezone.localdate()
        days_left = max(1, (goal.target_date - today).days)
        months_left = max(1, math.ceil(days_left / 30.0))
        return quantize_money(goal.remaining_amount / Decimal(months_left))

    @staticmethod
    def get_savings_summary(user) -> dict[str, Any]:
        """Aggregate savings totals across all active and completed goals."""
        goals = list(SavingsGoal.objects.filter(user=user))
        total_target = sum((g.target_amount for g in goals), Decimal("0.00"))
        total_saved = sum((g.current_amount for g in goals), Decimal("0.00"))
        completed_count = sum(1 for g in goals if g.status == SavingsGoal.Status.COMPLETED)
        overall_pct = (
            quantize_money((total_saved / total_target) * Decimal("100.00"))
            if total_target > Decimal("0.00")
            else Decimal("0.00")
        )
        return {
            "goal_count": len(goals),
            "completed_count": completed_count,
            "total_target": quantize_money(total_target),
            "total_saved": quantize_money(total_saved),
            "overall_progress_pct": min(overall_pct, Decimal("100.00")),
            "goals": goals,
        }
