"""Cash flow waterfall breakdown service for the Financial Dashboard."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.utils import timezone

from core.utils import get_month_bounds, quantize_money
from loans.models import LoanPayment
from savings.models import SavingsContribution
from transactions.models import Transaction


class CashFlowWaterfallService:
    """Computes a step-by-step monthly cash flow waterfall."""

    @staticmethod
    def get_monthly_waterfall(user, year: int | None = None, month: int | None = None) -> dict[str, Any]:
        """Break down Gross Income -> Essential -> Discretionary -> Debt -> Savings -> Unallocated."""
        today = timezone.localdate()
        ref = date(year or today.year, month or today.month, 1)
        start, end = get_month_bounds(ref)

        txns = Transaction.objects.filter(
            user=user,
            transaction_date__gte=start,
            transaction_date__lte=end,
        )
        income = quantize_money(
            txns.filter(transaction_type=Transaction.TransactionType.INCOME).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        essential_exp = quantize_money(
            txns.filter(
                transaction_type=Transaction.TransactionType.EXPENSE,
                expense_category__is_essential=True,
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        total_exp = quantize_money(
            txns.filter(transaction_type=Transaction.TransactionType.EXPENSE).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        discretionary_exp = quantize_money(max(Decimal("0.00"), total_exp - essential_exp))

        debt_payments = quantize_money(
            LoanPayment.objects.filter(
                user=user, payment_date__gte=start, payment_date__lte=end
            ).aggregate(total=Sum("amount_paid"))["total"]
            or Decimal("0.00")
        )
        goal_contributions = quantize_money(
            SavingsContribution.objects.filter(
                user=user, contribution_date__gte=start, contribution_date__lte=end
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        unallocated_surplus = quantize_money(
            income - essential_exp - discretionary_exp - debt_payments - goal_contributions
        )

        return {
            "year": ref.year,
            "month": ref.month,
            "steps": [
                {"label": "Gross Income", "amount": income, "kind": "inflow"},
                {"label": "Essential Expenses", "amount": -essential_exp, "kind": "outflow"},
                {"label": "Discretionary Expenses", "amount": -discretionary_exp, "kind": "outflow"},
                {"label": "Loan Repayments", "amount": -debt_payments, "kind": "outflow"},
                {"label": "Savings Contributions", "amount": -goal_contributions, "kind": "allocation"},
                {"label": "Unallocated Surplus", "amount": unallocated_surplus, "kind": "net"},
            ],
        }
