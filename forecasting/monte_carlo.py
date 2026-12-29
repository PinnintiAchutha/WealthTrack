"""Offline NumPy Monte Carlo wealth and savings trajectory simulator."""

from decimal import Decimal
from typing import Any

import numpy as np

from core.utils import quantize_money


class MonteCarloSimulator:
    """Runs local stochastic simulations for wealth growth (clearly labeled as estimates)."""

    @staticmethod
    def simulate_wealth_paths(
        initial_wealth: Decimal,
        monthly_contribution: Decimal,
        expected_annual_return_pct: Decimal = Decimal("7.0"),
        annual_volatility_pct: Decimal = Decimal("12.0"),
        years: int = 10,
        simulations: int = 500,
        target_wealth: Decimal | None = None,
        seed: int | None = 42,
    ) -> dict[str, Any]:
        """Simulate portfolio/savings outcomes using geometric Brownian motion."""
        rng = np.random.default_rng(seed)
        months = max(1, years * 12)
        sims = max(50, min(5000, simulations))

        mu_m = (float(expected_annual_return_pct) / 100.0) / 12.0
        sigma_m = (float(annual_volatility_pct) / 100.0) / np.sqrt(12.0)
        contrib = float(monthly_contribution)

        paths = np.zeros((sims, months + 1), dtype=float)
        paths[:, 0] = float(initial_wealth)

        shocks = rng.normal(loc=mu_m, scale=sigma_m, size=(sims, months))
        for m in range(1, months + 1):
            paths[:, m] = np.maximum(0.0, paths[:, m - 1] * (1.0 + shocks[:, m - 1]) + contrib)

        final_vals = paths[:, -1]
        p10, p25, p50, p75, p90 = np.percentile(final_vals, [10, 25, 50, 75, 90])

        prob_target = None
        if target_wealth is not None:
            prob_target = round(float(np.mean(final_vals >= float(target_wealth)) * 100.0), 1)

        return {
            "is_estimate": True,
            "disclaimer": "ESTIMATE ONLY: Stochastic Monte Carlo simulation using local NumPy RNG.",
            "years": years,
            "simulations": sims,
            "percentiles": {
                "p10": quantize_money(p10),
                "p25": quantize_money(p25),
                "p50_median": quantize_money(p50),
                "p75": quantize_money(p75),
                "p90": quantize_money(p90),
            },
            "mean_ending_wealth": quantize_money(float(np.mean(final_vals))),
            "probability_of_target_pct": prob_target,
        }
