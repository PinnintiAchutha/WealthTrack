"""Personal financial ratios and benchmark health evaluators."""

from decimal import Decimal
from typing import Any

from core.utils import quantize_money


class FinancialRatiosEngine:
    """Computes standard personal finance ratios and benchmark assessments."""

    @staticmethod
    def liquidity_ratio(liquid_assets: Decimal, monthly_expenses: Decimal) -> Decimal:
        """Months of expenses covered by liquid cash/savings."""
        if monthly_expenses <= Decimal("0.00"):
            return Decimal("0.00")
        return quantize_money(liquid_assets / monthly_expenses)

    @staticmethod
    def debt_to_asset_ratio(total_liabilities: Decimal, total_assets: Decimal) -> Decimal:
        """Percentage of total assets financed by debt."""
        if total_assets <= Decimal("0.00"):
            return Decimal("100.00") if total_liabilities > Decimal("0.00") else Decimal("0.00")
        return quantize_money((total_liabilities / total_assets) * Decimal("100.00"))

    @staticmethod
    def debt_service_ratio(monthly_debt_payments: Decimal, monthly_gross_income: Decimal) -> Decimal:
        """Percentage of monthly income consumed by debt obligations (DTI)."""
        if monthly_gross_income <= Decimal("0.00"):
            return Decimal("0.00")
        return quantize_money((monthly_debt_payments / monthly_gross_income) * Decimal("100.00"))

    @staticmethod
    def investment_to_net_worth_ratio(portfolio_value: Decimal, net_worth: Decimal) -> Decimal:
        """Percentage of net worth held in invested assets."""
        if net_worth <= Decimal("0.00"):
            return Decimal("0.00")
        return quantize_money((portfolio_value / net_worth) * Decimal("100.00"))

    @staticmethod
    def evaluate_all(
        liquid_assets: Decimal,
        total_assets: Decimal,
        total_liabilities: Decimal,
        portfolio_value: Decimal,
        monthly_income: Decimal,
        monthly_expenses: Decimal,
        monthly_debt_payments: Decimal,
    ) -> dict[str, Any]:
        """Compute all ratios with benchmark status labels."""
        net_worth = quantize_money(total_assets - total_liabilities)
        liq = FinancialRatiosEngine.liquidity_ratio(liquid_assets, monthly_expenses)
        dta = FinancialRatiosEngine.debt_to_asset_ratio(total_liabilities, total_assets)
        dti = FinancialRatiosEngine.debt_service_ratio(monthly_debt_payments, monthly_income)
        inv_nw = FinancialRatiosEngine.investment_to_net_worth_ratio(portfolio_value, net_worth)
        sav_rate = (
            quantize_money(((monthly_income - monthly_expenses) / monthly_income) * Decimal("100.00"))
            if monthly_income > Decimal("0.00")
            else Decimal("0.00")
        )

        return {
            "liquidity_months": {"value": liq, "benchmark": ">= 6.0", "status": "healthy" if liq >= 6 else ("watch" if liq >= 3 else "risk")},
            "debt_to_asset_pct": {"value": dta, "benchmark": "<= 40.0%", "status": "healthy" if dta <= 40 else ("watch" if dta <= 65 else "risk")},
            "debt_service_pct": {"value": dti, "benchmark": "<= 36.0%", "status": "healthy" if dti <= 36 else ("watch" if dti <= 45 else "risk")},
            "savings_rate_pct": {"value": sav_rate, "benchmark": ">= 20.0%", "status": "healthy" if sav_rate >= 20 else ("watch" if sav_rate >= 10 else "risk")},
            "investment_to_net_worth_pct": {"value": inv_nw, "benchmark": ">= 25.0%", "status": "healthy" if inv_nw >= 25 else "watch"},
        }
