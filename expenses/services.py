"""Business logic for expense tracking, merchant analytics, and date-based reports."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Count, Sum
from django.utils import timezone

from core.utils import get_month_bounds, quantize_money
from transactions.models import ExpenseCategory, Transaction
from transactions.services import TransactionService


class ExpenseService:
    """Service layer for expense management and reporting."""

    @staticmethod
    def get_expense_queryset(
        user,
        start_date: date | None = None,
        end_date: date | None = None,
        category_id: str | None = None,
        payment_method: str | None = None,
        search_query: str | None = None,
    ):
        """Return filtered expense transactions for the user."""
        return TransactionService.filter_transactions(
            user=user,
            transaction_type=Transaction.TransactionType.EXPENSE,
            start_date=start_date,
            end_date=end_date,
            category_id=category_id,
            payment_method=payment_method,
            search_query=search_query,
        )

    @staticmethod
    def get_monthly_summary(user, year: int | None = None, month: int | None = None) -> dict[str, Any]:
        """Compute total expenses and category breakdown for a month."""
        today = timezone.localdate()
        ref = date(year or today.year, month or today.month, 1)
        start, end = get_month_bounds(ref)
        qs = ExpenseService.get_expense_queryset(user, start_date=start, end_date=end)

        total = qs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        by_category = list(
            qs.values("expense_category__name", "expense_category__color", "expense_category__is_essential")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("-total")
        )
        by_merchant = list(
            qs.exclude(merchant="")
            .values("merchant")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("-total")[:10]
        )
        by_payment_method = list(
            qs.values("payment_method")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("-total")
        )
        return {
            "year": ref.year,
            "month": ref.month,
            "total_expenses": quantize_money(total),
            "count": qs.count(),
            "by_category": by_category,
            "by_merchant": by_merchant,
            "by_payment_method": by_payment_method,
        }

    @staticmethod
    def create_custom_category(
        user,
        name: str,
        is_essential: bool = False,
        color: str = "#dc2626",
    ) -> ExpenseCategory:
        """Create a user-specific expense category."""
        return ExpenseCategory.objects.create(
            user=user,
            name=name.strip(),
            is_essential=is_essential,
            color=color,
            is_system=False,
        )
