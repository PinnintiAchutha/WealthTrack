"""Annual tax-ready financial summary report generator."""

from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.utils import timezone

from core.tax_engine import OfflineTaxEstimator
from core.utils import get_year_bounds, quantize_money
from investments.models import InvestmentTransaction
from loans.models import LoanPayment
from transactions.models import Transaction


class TaxSummaryReportService:
    """Compiles an annual tax preparation summary from local WealthTrack records."""

    @staticmethod
    def generate_annual_tax_summary(
        user,
        year: int | None = None,
        regime: str = "US_SINGLE",
    ) -> dict[str, Any]:
        """Aggregate annual income streams, loan interest paid, dividends, and tax estimates."""
        y = year or timezone.localdate().year
        start, end = get_year_bounds(y)

        txns = Transaction.objects.filter(
            user=user,
            transaction_date__gte=start,
            transaction_date__lte=end,
        )
        income_by_stream = list(
            txns.filter(transaction_type=Transaction.TransactionType.INCOME)
            .values("income_category__income_type", "income_category__name")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )
        gross_income = quantize_money(
            sum((Decimal(str(r["total"])) for r in income_by_stream), Decimal("0.00"))
        )

        loan_interest_paid = quantize_money(
            LoanPayment.objects.filter(
                user=user,
                payment_date__gte=start,
                payment_date__lte=end,
            ).aggregate(total=Sum("interest_component"))["total"]
            or Decimal("0.00")
        )

        dividends_received = quantize_money(
            sum(
                (
                    t.total_amount
                    for t in InvestmentTransaction.objects.filter(
                        user=user,
                        action_type__in=[
                            InvestmentTransaction.ActionType.DIVIDEND,
                            InvestmentTransaction.ActionType.INTEREST,
                        ],
                        transaction_date__gte=start,
                        transaction_date__lte=end,
                    )
                ),
                Decimal("0.00"),
            )
        )

        tax_estimate = OfflineTaxEstimator.estimate_income_tax(
            gross_annual_income=gross_income + dividends_received,
            regime=regime,
        )

        return {
            "year": y,
            "is_estimate": True,
            "gross_income": gross_income,
            "dividends_and_interest": dividends_received,
            "loan_interest_paid": loan_interest_paid,
            "income_by_stream": income_by_stream,
            "estimated_tax_summary": tax_estimate,
        }
