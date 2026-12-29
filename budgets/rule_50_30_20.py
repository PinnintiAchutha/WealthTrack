"""50/30/20 (Needs / Wants / Savings) budgeting framework analyzer."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.utils import timezone

from core.utils import get_month_bounds, quantize_money
from transactions.models import Transaction


class Rule503020Analyzer:
    """Evaluates monthly cash flow against the 50% Needs, 30% Wants, 20% Savings rule."""

    @staticmethod
    def analyze_month(user, year: int | None = None, month: int | None = None) -> dict[str, Any]:
        """Compute actual vs target 50/30/20 breakdown for a user's month."""
        today = timezone.localdate()
        ref = date(year or today.year, month or today.month, 1)
        start, end = get_month_bounds(ref)

        qs = Transaction.objects.filter(
            user=user,
            transaction_date__gte=start,
            transaction_date__lte=end,
        ).select_related("expense_category")

        income = quantize_money(
            qs.filter(transaction_type=Transaction.TransactionType.INCOME).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        needs = quantize_money(
            qs.filter(
                transaction_type=Transaction.TransactionType.EXPENSE,
                expense_category__is_essential=True,
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        total_expenses = quantize_money(
            qs.filter(transaction_type=Transaction.TransactionType.EXPENSE).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        wants = quantize_money(max(Decimal("0.00"), total_expenses - needs))
        savings = quantize_money(income - total_expenses)

        def _pct(part: Decimal) -> Decimal:
            if income <= Decimal("0.00"):
                return Decimal("0.00")
            return quantize_money((part / income) * Decimal("100.00"))

        return {
            "year": ref.year,
            "month": ref.month,
            "income": income,
            "needs": {"actual": needs, "target": quantize_money(income * Decimal("0.50")), "pct": _pct(needs), "target_pct": Decimal("50.00")},
            "wants": {"actual": wants, "target": quantize_money(income * Decimal("0.30")), "pct": _pct(wants), "target_pct": Decimal("30.00")},
            "savings": {"actual": savings, "target": quantize_money(income * Decimal("0.20")), "pct": _pct(savings), "target_pct": Decimal("20.00")},
        }
