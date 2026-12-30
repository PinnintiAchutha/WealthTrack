"""Dividend and fixed-income yield tracker for Investment holdings."""

from decimal import Decimal
from typing import Any

from core.utils import quantize_money
from investments.models import Investment, InvestmentTransaction


class DividendTrackerService:
    """Computes total dividends/interest received and yield metrics per holding."""

    @staticmethod
    def get_income_summary(user) -> dict[str, Any]:
        """Aggregate dividend and interest inflows across all holdings."""
        txns = InvestmentTransaction.objects.filter(
            user=user,
            action_type__in=[
                InvestmentTransaction.ActionType.DIVIDEND,
                InvestmentTransaction.ActionType.INTEREST,
            ],
        ).select_related("investment")

        by_investment: dict[str, Decimal] = {}
        total_income = Decimal("0.00")
        for t in txns:
            amt = t.total_amount
            total_income += amt
            inv_id = str(t.investment_id)
            by_investment[inv_id] = by_investment.get(inv_id, Decimal("0.00")) + amt

        holdings = Investment.objects.filter(user=user)
        yield_rows: list[dict[str, Any]] = []
        for h in holdings:
            div_amt = quantize_money(by_investment.get(str(h.id), Decimal("0.00")))
            yoc = (
                quantize_money((div_amt / h.cost_basis) * Decimal("100.00"))
                if h.cost_basis > Decimal("0.00")
                else Decimal("0.00")
            )
            yield_rows.append(
                {
                    "investment_id": str(h.id),
                    "name": h.name,
                    "income_received": div_amt,
                    "yield_on_cost_pct": yoc,
                }
            )

        return {
            "total_dividend_and_interest": quantize_money(total_income),
            "holdings": yield_rows,
        }
