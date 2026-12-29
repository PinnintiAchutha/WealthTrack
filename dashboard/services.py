"""Aggregation service for the main Financial Dashboard."""

from datetime import date
from decimal import Decimal
from typing import Any

from dateutil.relativedelta import relativedelta
from django.db.models import Sum
from django.utils import timezone

from accounts.services import AccountService
from budgets.services import BudgetService
from core.utils import get_month_bounds, quantize_money
from investments.services import InvestmentService
from loans.services import LoanService
from savings.services import SavingsService
from transactions.models import Transaction


class DashboardService:
    """Computes KPIs, cash flow trends, and breakdowns for the main dashboard."""

    @staticmethod
    def get_dashboard_data(
        user,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Any]:
        """Aggregate all dashboard KPIs and chart datasets for a date window."""
        today = timezone.localdate()
        default_start, default_end = get_month_bounds(today)
        period_start = start_date or default_start
        period_end = end_date or default_end

        account_summary = AccountService.get_account_summary(user)
        budget_report = BudgetService.get_budget_comparison_report(user)
        savings_summary = SavingsService.get_savings_summary(user)
        portfolio_summary = InvestmentService.get_portfolio_summary(user)
        debt_summary = LoanService.get_debt_summary(user)

        period_txns = Transaction.objects.filter(
            user=user,
            transaction_date__gte=period_start,
            transaction_date__lte=period_end,
        )
        total_income = quantize_money(
            period_txns.filter(transaction_type=Transaction.TransactionType.INCOME).aggregate(
                total=Sum("amount")
            )["total"]
            or Decimal("0.00")
        )
        total_expenses = quantize_money(
            period_txns.filter(transaction_type=Transaction.TransactionType.EXPENSE).aggregate(
                total=Sum("amount")
            )["total"]
            or Decimal("0.00")
        )
        monthly_savings = quantize_money(total_income - total_expenses)
        savings_rate = (
            quantize_money((monthly_savings / total_income) * Decimal("100.00"))
            if total_income > Decimal("0.00")
            else Decimal("0.00")
        )

        budget_utilization_pct = (
            quantize_money((budget_report["total_spent"] / budget_report["total_limit"]) * Decimal("100.00"))
            if budget_report["total_limit"] > Decimal("0.00")
            else Decimal("0.00")
        )

        expense_breakdown = list(
            period_txns.filter(transaction_type=Transaction.TransactionType.EXPENSE)
            .values("expense_category__name", "expense_category__color")
            .annotate(total=Sum("amount"))
            .order_by("-total")[:8]
        )

        # 6-month Income vs Expenses trend
        trend_labels: list[str] = []
        trend_income: list[float] = []
        trend_expenses: list[float] = []
        for offset in range(5, -1, -1):
            m_ref = today - relativedelta(months=offset)
            m_start, m_end = get_month_bounds(m_ref)
            m_qs = Transaction.objects.filter(
                user=user,
                transaction_date__gte=m_start,
                transaction_date__lte=m_end,
            )
            inc = m_qs.filter(transaction_type=Transaction.TransactionType.INCOME).aggregate(
                total=Sum("amount")
            )["total"] or Decimal("0.00")
            exp = m_qs.filter(transaction_type=Transaction.TransactionType.EXPENSE).aggregate(
                total=Sum("amount")
            )["total"] or Decimal("0.00")
            trend_labels.append(m_ref.strftime("%b %Y"))
            trend_income.append(float(inc))
            trend_expenses.append(float(exp))

        recent_transactions = Transaction.objects.filter(user=user).select_related(
            "account", "income_category", "expense_category"
        )[:10]

        return {
            "period_start": period_start,
            "period_end": period_end,
            "total_balance": account_summary["total_balance"],
            "net_worth": account_summary["net_worth"],
            "total_income": total_income,
            "total_expenses": total_expenses,
            "monthly_savings": monthly_savings,
            "savings_rate": savings_rate,
            "budget_utilization_pct": budget_utilization_pct,
            "budget_report": budget_report,
            "savings_summary": savings_summary,
            "portfolio_value": portfolio_summary["total_value"],
            "total_debt": debt_summary["total_outstanding"],
            "expense_breakdown": expense_breakdown,
            "trend_labels": trend_labels,
            "trend_income": trend_income,
            "trend_expenses": trend_expenses,
            "recent_transactions": recent_transactions,
        }
