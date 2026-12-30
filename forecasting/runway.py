"""Cash runway and burn-rate stress-test estimator."""

from decimal import Decimal
from typing import Any

from accounts.services import AccountService
from core.utils import quantize_money


class CashRunwayEstimator:
    """Estimates months of liquid cash runway under baseline and stress scenarios."""

    @staticmethod
    def estimate_runway(
        liquid_cash: Decimal,
        monthly_essential_expenses: Decimal,
        monthly_discretionary_expenses: Decimal = Decimal("0.00"),
        monthly_income: Decimal = Decimal("0.00"),
    ) -> dict[str, Any]:
        """Compute runway months under zero-income, 50%-income, and austere scenarios."""
        cash = max(Decimal("0.00"), quantize_money(liquid_cash))
        essential = max(Decimal("0.00"), quantize_money(monthly_essential_expenses))
        total_burn = essential + max(Decimal("0.00"), quantize_money(monthly_discretionary_expenses))
        income = max(Decimal("0.00"), quantize_money(monthly_income))

        def _months(net_burn: Decimal) -> float | None:
            if net_burn <= Decimal("0.00"):
                return None  # Sustainable / infinite runway
            return round(float(cash / net_burn), 1)

        return {
            "is_estimate": True,
            "liquid_cash": cash,
            "full_spend_zero_income_months": _months(total_burn),
            "austere_zero_income_months": _months(essential),
            "half_income_stress_months": _months(total_burn - (income * Decimal("0.50"))),
            "baseline_net_burn": quantize_money(total_burn - income),
        }

    @staticmethod
    def estimate_for_user(user, monthly_essential: Decimal, monthly_discretionary: Decimal, monthly_income: Decimal) -> dict[str, Any]:
        summary = AccountService.get_account_summary(user)
        return CashRunwayEstimator.estimate_runway(
            liquid_cash=summary["total_assets"],
            monthly_essential_expenses=monthly_essential,
            monthly_discretionary_expenses=monthly_discretionary,
            monthly_income=monthly_income,
        )
