"""Priority-weighted savings allocation optimizer and round-up simulator."""

from decimal import Decimal
from typing import Any

from core.utils import quantize_money
from savings.models import SavingsGoal
from transactions.models import Transaction


class SavingsOptimizerService:
    """Optimizes monthly savings surplus allocation across active SavingsGoals."""

    @staticmethod
    def allocate_monthly_surplus(user, monthly_surplus: Decimal) -> list[dict[str, Any]]:
        """Distribute available monthly surplus across active goals weighted by priority."""
        surplus = quantize_money(monthly_surplus)
        if surplus <= Decimal("0.00"):
            return []

        goals = list(
            SavingsGoal.objects.filter(user=user, status=SavingsGoal.Status.ACTIVE).order_by("priority", "target_date")
        )
        incomplete = [g for g in goals if g.remaining_amount > Decimal("0.00")]
        if not incomplete:
            return []

        # Higher priority (1 is highest) gets weight (6 - priority)
        weights = [max(1, 6 - min(5, g.priority)) for g in incomplete]
        total_weight = sum(weights)

        allocations: list[dict[str, Any]] = []
        remaining_pool = surplus

        for idx, goal in enumerate(incomplete):
            if remaining_pool <= Decimal("0.00"):
                break
            share = quantize_money((surplus * Decimal(weights[idx])) / Decimal(total_weight))
            allocated = min(share, goal.remaining_amount, remaining_pool)
            remaining_pool = quantize_money(remaining_pool - allocated)
            allocations.append(
                {
                    "goal_id": str(goal.id),
                    "goal_name": goal.name,
                    "priority": goal.priority,
                    "remaining_needed": goal.remaining_amount,
                    "recommended_allocation": allocated,
                }
            )
        return allocations

    @staticmethod
    def simulate_roundup_savings(user, round_to: int = 5) -> dict[str, Any]:
        """Simulate spare-change round-up savings from historical expense transactions."""
        step = Decimal(str(max(1, round_to)))
        expenses = Transaction.objects.filter(
            user=user, transaction_type=Transaction.TransactionType.EXPENSE
        ).values_list("amount", flat=True)

        total_roundup = Decimal("0.00")
        count = 0
        for amt in expenses:
            count += 1
            remainder = amt % step
            if remainder > Decimal("0.00"):
                total_roundup += step - remainder

        return {
            "round_to_nearest": step,
            "expense_count": count,
            "simulated_roundup_total": quantize_money(total_roundup),
        }
