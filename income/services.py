"""Business logic for income tracking, monthly summaries, and yearly reports."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from core.utils import get_month_bounds, get_year_bounds, quantize_money
from transactions.models import IncomeCategory, Transaction
from transactions.services import TransactionService


class IncomeService:
    """Service layer for income management and reporting."""

    @staticmethod
    def get_income_queryset(user, start_date: date | None = None, end_date: date | None = None):
        """Return income transactions for the user."""
        return TransactionService.filter_transactions(
            user=user,
            transaction_type=Transaction.TransactionType.INCOME,
            start_date=start_date,
            end_date=end_date,
        )

    @staticmethod
    def get_monthly_summary(user, year: int | None = None, month: int | None = None) -> dict[str, Any]:
        """Compute total income and category breakdown for a given month."""
        today = timezone.localdate()
        ref = date(year or today.year, month or today.month, 1)
        start, end = get_month_bounds(ref)
        qs = IncomeService.get_income_queryset(user, start, end)

        total = qs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        by_category = list(
            qs.values("income_category__name", "income_category__income_type", "income_category__color")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )
        return {
            "year": ref.year,
            "month": ref.month,
            "total_income": quantize_money(total),
            "count": qs.count(),
            "by_category": by_category,
        }

    @staticmethod
    def get_yearly_report(user, year: int | None = None) -> dict[str, Any]:
        """Compute monthly income series and stream totals for a calendar year."""
        y = year or timezone.localdate().year
        start, end = get_year_bounds(y)
        qs = IncomeService.get_income_queryset(user, start, end)

        total_year = qs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        monthly_rows = list(
            qs.annotate(month_dt=TruncMonth("transaction_date"))
            .values("month_dt")
            .annotate(total=Sum("amount"))
            .order_by("month_dt")
        )
        monthly_map = {row["month_dt"].month: float(row["total"]) for row in monthly_rows if row["month_dt"]}
        monthly_series = [monthly_map.get(m, 0.0) for m in range(1, 13)]

        by_stream = list(
            qs.values("income_category__income_type", "income_category__name")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )
        return {
            "year": y,
            "total_income": quantize_money(total_year),
            "monthly_average": quantize_money(total_year / Decimal("12")),
            "monthly_series": monthly_series,
            "by_stream": by_stream,
        }

    @staticmethod
    def create_custom_category(
        user,
        name: str,
        income_type: str = IncomeCategory.IncomeStreamType.OTHER,
        color: str = "#16a34a",
    ) -> IncomeCategory:
        """Create a user-specific income category."""
        return IncomeCategory.objects.create(
            user=user,
            name=name.strip(),
            income_type=income_type,
            color=color,
            is_system=False,
        )
