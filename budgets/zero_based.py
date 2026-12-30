"""Zero-based budgeting allocator service."""

from decimal import Decimal
from typing import Any

from core.utils import quantize_money


class ZeroBasedBudgetAllocator:
    """Validates and balances zero-based budget plans where every dollar is assigned."""

    @staticmethod
    def evaluate_plan(
        monthly_income: Decimal,
        allocations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Evaluate whether total allocations equal monthly income (unassigned == 0)."""
        income = quantize_money(monthly_income)
        total_assigned = Decimal("0.00")
        by_bucket: dict[str, Decimal] = {"expenses": Decimal("0.00"), "debt": Decimal("0.00"), "savings": Decimal("0.00")}

        for item in allocations:
            amt = quantize_money(item.get("amount", Decimal("0.00")))
            bucket = item.get("bucket", "expenses")
            total_assigned += amt
            by_bucket[bucket] = quantize_money(by_bucket.get(bucket, Decimal("0.00")) + amt)

        unassigned = quantize_money(income - total_assigned)
        return {
            "monthly_income": income,
            "total_assigned": quantize_money(total_assigned),
            "unassigned_amount": unassigned,
            "is_zero_based_balanced": unassigned == Decimal("0.00"),
            "status": "balanced" if unassigned == Decimal("0.00") else ("surplus" if unassigned > 0 else "over_allocated"),
            "by_bucket": by_bucket,
        }
