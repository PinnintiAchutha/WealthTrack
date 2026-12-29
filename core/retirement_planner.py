"""Offline retirement and FIRE (Financial Independence, Retire Early) planning engine."""

from decimal import Decimal
from typing import Any

from core.utils import quantize_money


class RetirementPlanner:
    """Computes FIRE targets, inflation-adjusted corpus projections, and drawdown schedules."""

    @staticmethod
    def calculate_fire_targets(
        annual_expenses: Decimal,
        safe_withdrawal_rate_pct: Decimal = Decimal("4.00"),
    ) -> dict[str, Decimal]:
        """Compute Lean, Standard, and Fat FIRE targets from annual expenses."""
        exp = max(Decimal("0.00"), quantize_money(annual_expenses))
        swr = max(Decimal("0.50"), Decimal(str(safe_withdrawal_rate_pct))) / Decimal("100.0")
        standard_fire = quantize_money(exp / swr)
        return {
            "lean_fire": quantize_money(standard_fire * Decimal("0.75")),
            "standard_fire": standard_fire,
            "fat_fire": quantize_money(standard_fire * Decimal("1.50")),
        }

    @staticmethod
    def project_retirement_corpus(
        current_age: int,
        retirement_age: int,
        current_corpus: Decimal,
        monthly_investment: Decimal,
        expected_annual_return_pct: Decimal = Decimal("8.0"),
        annual_inflation_pct: Decimal = Decimal("3.0"),
    ) -> dict[str, Any]:
        """Project nominal and inflation-adjusted real retirement corpus year by year."""
        years = max(0, retirement_age - current_age)
        nominal_r = float(expected_annual_return_pct) / 100.0
        inflation_r = float(annual_inflation_pct) / 100.0
        monthly_r = nominal_r / 12.0

        balance = float(current_corpus)
        total_invested = float(current_corpus)
        monthly_pmt = float(monthly_investment)
        yearly_schedule: list[dict[str, Any]] = []

        for yr in range(1, years + 1):
            for _ in range(12):
                balance = balance * (1.0 + monthly_r) + monthly_pmt
                total_invested += monthly_pmt
            real_balance = balance / ((1.0 + inflation_r) ** yr)
            yearly_schedule.append(
                {
                    "year": yr,
                    "age": current_age + yr,
                    "nominal_corpus": quantize_money(balance),
                    "real_corpus": quantize_money(real_balance),
                    "total_invested": quantize_money(total_invested),
                }
            )

        final_nominal = quantize_money(balance)
        final_real = quantize_money(balance / ((1.0 + inflation_r) ** years)) if years > 0 else final_nominal
        return {
            "is_estimate": True,
            "years_to_retirement": years,
            "projected_nominal_corpus": final_nominal,
            "projected_real_corpus": final_real,
            "total_invested": quantize_money(total_invested),
            "yearly_schedule": yearly_schedule,
        }

    @staticmethod
    def simulate_drawdown(
        starting_corpus: Decimal,
        annual_withdrawal: Decimal,
        expected_return_pct: Decimal = Decimal("5.0"),
        inflation_pct: Decimal = Decimal("3.0"),
        max_years: int = 40,
    ) -> dict[str, Any]:
        """Simulate post-retirement portfolio longevity with inflation-indexed withdrawals."""
        corpus = float(starting_corpus)
        withdrawal = float(annual_withdrawal)
        r = float(expected_return_pct) / 100.0
        inf = float(inflation_pct) / 100.0

        years_lasted = 0
        for yr in range(1, max_years + 1):
            corpus = corpus * (1.0 + r) - withdrawal
            if corpus <= 0:
                corpus = 0.0
                break
            years_lasted = yr
            withdrawal *= 1.0 + inf

        return {
            "is_estimate": True,
            "survived_full_horizon": corpus > 0,
            "years_lasted": years_lasted,
            "ending_corpus": quantize_money(corpus),
        }
