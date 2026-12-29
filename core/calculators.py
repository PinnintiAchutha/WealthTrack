"""Local offline financial calculators (compound interest, retirement, debt payoff, savings)."""

from decimal import Decimal
import math
from typing import Any

from core.utils import quantize_money


class FinancialCalculators:
    """Pure local financial math calculators with zero external dependencies."""

    @staticmethod
    def compound_interest(
        principal: Decimal,
        annual_rate_pct: Decimal,
        years: int,
        compounds_per_year: int = 12,
        monthly_contribution: Decimal = Decimal("0.00"),
    ) -> dict[str, Decimal]:
        """Compute future value of principal + recurring monthly contributions."""
        p = float(principal)
        r = float(annual_rate_pct) / 100.0
        n = max(1, compounds_per_year)
        t = max(0, years)
        pmt = float(monthly_contribution)

        if r == 0.0:
            fv = p + (pmt * 12 * t)
        else:
            fv_principal = p * ((1 + r / n) ** (n * t))
            monthly_r = r / 12.0
            total_months = t * 12
            fv_contrib = pmt * (((1 + monthly_r) ** total_months - 1) / monthly_r) if total_months > 0 else 0.0
            fv = fv_principal + fv_contrib

        total_contributed = Decimal(str(p)) + (Decimal(str(pmt)) * Decimal(12 * t))
        fv_dec = quantize_money(fv)
        interest_earned = quantize_money(fv_dec - total_contributed)
        return {
            "future_value": fv_dec,
            "total_contributed": quantize_money(total_contributed),
            "interest_earned": interest_earned,
        }

    @staticmethod
    def debt_payoff_simulation(
        debts: list[dict[str, Any]],
        extra_monthly_payment: Decimal = Decimal("0.00"),
        strategy: str = "avalanche",
    ) -> dict[str, Any]:
        """Simulate Snowball (lowest balance first) vs Avalanche (highest APR first) debt payoff."""
        if not debts:
            return {"months": 0, "total_interest_paid": Decimal("0.00"), "strategy": strategy}

        active = [
            {
                "name": d["name"],
                "balance": float(d["balance"]),
                "rate": float(d["annual_rate_pct"]) / 100.0 / 12.0,
                "min_payment": float(d["min_payment"]),
            }
            for d in debts
            if float(d["balance"]) > 0
        ]
        months = 0
        total_interest = 0.0
        extra = float(extra_monthly_payment)

        while active and months < 600:
            months += 1
            if strategy == "snowball":
                active.sort(key=lambda x: x["balance"])
            else:
                active.sort(key=lambda x: x["rate"], reverse=True)

            available_extra = extra
            for item in active:
                interest = item["balance"] * item["rate"]
                total_interest += interest
                item["balance"] += interest
                pay = min(item["balance"], item["min_payment"])
                item["balance"] -= pay

            for item in active:
                if available_extra <= 0:
                    break
                if item["balance"] > 0:
                    extra_pay = min(item["balance"], available_extra)
                    item["balance"] -= extra_pay
                    available_extra -= extra_pay

            active = [d for d in active if d["balance"] > 0.01]

        return {
            "months": months,
            "total_interest_paid": quantize_money(total_interest),
            "strategy": strategy,
        }

    @staticmethod
    def rule_of_72(annual_rate_pct: Decimal) -> Decimal:
        """Estimate years required to double an investment at a fixed annual return."""
        rate = float(annual_rate_pct)
        if rate <= 0:
            return Decimal("0.00")
        return quantize_money(72.0 / rate)

    @staticmethod
    def savings_time_to_goal(
        current_savings: Decimal,
        target_amount: Decimal,
        monthly_deposit: Decimal,
        annual_yield_pct: Decimal = Decimal("0.00"),
    ) -> int:
        """Estimate months needed to reach a savings target."""
        cur = float(current_savings)
        target = float(target_amount)
        dep = float(monthly_deposit)
        if cur >= target:
            return 0
        if dep <= 0 and float(annual_yield_pct) <= 0:
            return -1

        r = float(annual_yield_pct) / 100.0 / 12.0
        months = 0
        while cur < target and months < 1200:
            months += 1
            cur = cur * (1 + r) + dep
        return months if cur >= target else -1
