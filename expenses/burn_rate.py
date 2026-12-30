"""Daily expense burn rate and end-of-month pace projector."""

from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.utils import timezone

from core.utils import quantize_money
from transactions.models import Transaction


class ExpenseBurnRateService:
    """Computes daily burn rate and projected month-end spending pace."""

    @staticmethod
    def get_monthly_burn_rate(user, target_date: date | None = None) -> dict[str, Any]:
        """Calculate daily spend velocity and projected end-of-month total."""
        ref = target_date or timezone.localdate()
        days_in_month = monthrange(ref.year, ref.month)[1]
        elapsed_days = max(1, ref.day)
        month_start = ref.replace(day=1)

        spent_so_far = quantize_money(
            Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.EXPENSE,
                transaction_date__gte=month_start,
                transaction_date__lte=ref,
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        daily_burn = quantize_money(spent_so_far / Decimal(elapsed_days))
        projected_eom = quantize_money(daily_burn * Decimal(days_in_month))

        return {
            "is_estimate": True,
            "as_of_date": ref.isoformat(),
            "elapsed_days": elapsed_days,
            "days_in_month": days_in_month,
            "spent_so_far": spent_so_far,
            "daily_burn_rate": daily_burn,
            "projected_month_end_spend": projected_eom,
        }
