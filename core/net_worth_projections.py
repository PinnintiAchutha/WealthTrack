"""Multi-scenario offline net worth projection engine."""

from decimal import Decimal
from typing import Any

from core.utils import quantize_money


class NetWorthProjectionEngine:
    """Projects future net worth across conservative, baseline, and optimistic scenarios."""

    DEFAULT_SCENARIOS = {
        "conservative": Decimal("4.00"),
        "baseline": Decimal("7.00"),
        "optimistic": Decimal("10.00"),
    }

    @staticmethod
    def project_single_scenario(
        starting_assets: Decimal,
        starting_liabilities: Decimal,
        monthly_savings_addition: Decimal,
        monthly_debt_paydown: Decimal,
        annual_asset_growth_pct: Decimal,
        years: int = 10,
    ) -> list[dict[str, Any]]:
        """Simulate year-by-year net worth evolution."""
        assets = float(starting_assets)
        liabilities = float(starting_liabilities)
        monthly_rate = float(annual_asset_growth_pct) / 100.0 / 12.0
        savings_add = float(monthly_savings_addition)
        debt_pay = float(monthly_debt_paydown)

        timeline: list[dict[str, Any]] = []
        for yr in range(1, max(1, years) + 1):
            for _ in range(12):
                assets = assets * (1.0 + monthly_rate) + savings_add
                liabilities = max(0.0, liabilities - debt_pay)
            timeline.append(
                {
                    "year": yr,
                    "projected_assets": quantize_money(assets),
                    "projected_liabilities": quantize_money(liabilities),
                    "projected_net_worth": quantize_money(assets - liabilities),
                }
            )
        return timeline

    @classmethod
    def project_all_scenarios(
        cls,
        starting_assets: Decimal,
        starting_liabilities: Decimal,
        monthly_savings_addition: Decimal,
        monthly_debt_paydown: Decimal,
        years: int = 10,
    ) -> dict[str, Any]:
        """Generate multi-scenario net worth projections clearly labeled as estimates."""
        results = {}
        for name, rate in cls.DEFAULT_SCENARIOS.items():
            results[name] = cls.project_single_scenario(
                starting_assets=starting_assets,
                starting_liabilities=starting_liabilities,
                monthly_savings_addition=monthly_savings_addition,
                monthly_debt_paydown=monthly_debt_paydown,
                annual_asset_growth_pct=rate,
                years=years,
            )
        return {
            "is_estimate": True,
            "years": years,
            "scenarios": results,
        }
