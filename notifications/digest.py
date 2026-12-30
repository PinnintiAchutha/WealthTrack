"""Internal daily/weekly financial digest compiler."""

from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.utils import timezone

from budgets.services import BudgetService
from core.utils import quantize_money
from recurring.services import RecurringService
from transactions.models import Transaction


class FinancialDigestService:
    """Compiles a structured local financial digest for a user."""

    @staticmethod
    def build_digest(user, days: int = 7) -> dict[str, Any]:
        """Summarize recent cash flow, top expenses, upcoming bills, and budget warnings."""
        today = timezone.localdate()
        start = today - timedelta(days=max(1, days))

        qs = Transaction.objects.filter(
            user=user,
            transaction_date__gte=start,
            transaction_date__lte=today,
        )
        income = quantize_money(
            qs.filter(transaction_type=Transaction.TransactionType.INCOME).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        expenses = quantize_money(
            qs.filter(transaction_type=Transaction.TransactionType.EXPENSE).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        top_expenses = [
            {
                "title": t.title,
                "amount": t.amount,
                "date": t.transaction_date.isoformat(),
                "category": t.category_name,
            }
            for t in qs.filter(transaction_type=Transaction.TransactionType.EXPENSE)
            .select_related("expense_category")
            .order_by("-amount")[:5]
        ]

        upcoming_recurring = [
            {
                "title": r.title,
                "amount": r.amount,
                "next_run_date": r.next_run_date.isoformat(),
            }
            for r in RecurringService.get_upcoming_payments(user, days_ahead=days)
        ]

        budget_warnings = [
            {
                "budget": b["budget"].name,
                "utilization_pct": b["utilization_pct"],
                "status": b["status"],
            }
            for b in BudgetService.get_user_budgets_status(user)
            if b["is_warning"] or b["is_overspent"]
        ]

        return {
            "period_days": days,
            "period_start": start.isoformat(),
            "period_end": today.isoformat(),
            "income": income,
            "expenses": expenses,
            "net_cashflow": quantize_money(income - expenses),
            "top_expenses": top_expenses,
            "upcoming_recurring": upcoming_recurring,
            "budget_warnings": budget_warnings,
        }
