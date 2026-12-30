"""Budget rollover carry-forward calculation service."""

from datetime import date
from decimal import Decimal
from typing import Any

from dateutil.relativedelta import relativedelta
from django.utils import timezone

from budgets.models import Budget
from budgets.services import BudgetService
from core.utils import quantize_money


class BudgetRolloverService:
    """Computes effective budget limits with unspent rollover from the prior period."""

    @staticmethod
    def get_effective_budget_with_rollover(budget: Budget, target_date: date | None = None) -> dict[str, Any]:
        """Calculate previous period surplus and effective current period limit."""
        ref = target_date or timezone.localdate()
        cur_status = BudgetService.calculate_budget_status(budget, reference_date=ref)

        if not budget.rollover_enabled or budget.period_type != Budget.PeriodType.MONTHLY:
            return {
                "budget_id": str(budget.id),
                "rollover_enabled": budget.rollover_enabled,
                "base_limit": budget.limit_amount,
                "rollover_carry_forward": Decimal("0.00"),
                "effective_limit": budget.limit_amount,
                "current_spent": cur_status["spent_amount"],
                "effective_remaining": cur_status["remaining_amount"],
            }

        prev_ref = ref - relativedelta(months=1)
        prev_status = BudgetService.calculate_budget_status(budget, reference_date=prev_ref)
        carry_forward = max(Decimal("0.00"), prev_status["remaining_amount"])
        effective_limit = quantize_money(budget.limit_amount + carry_forward)
        effective_remaining = quantize_money(effective_limit - cur_status["spent_amount"])

        return {
            "budget_id": str(budget.id),
            "rollover_enabled": True,
            "base_limit": budget.limit_amount,
            "rollover_carry_forward": carry_forward,
            "effective_limit": effective_limit,
            "current_spent": cur_status["spent_amount"],
            "effective_remaining": effective_remaining,
        }
