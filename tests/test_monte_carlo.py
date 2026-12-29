"""Tests for MonteCarloSimulator."""

from decimal import Decimal

import pytest

from forecasting.monte_carlo import MonteCarloSimulator


@pytest.mark.unit
def test_monte_carlo_percentiles_ordered_and_labeled():
    res = MonteCarloSimulator.simulate_wealth_paths(
        initial_wealth=Decimal("20000.00"),
        monthly_contribution=Decimal("1000.00"),
        expected_annual_return_pct=Decimal("7.5"),
        annual_volatility_pct=Decimal("14.0"),
        years=10,
        simulations=300,
        target_wealth=Decimal("150000.00"),
        seed=123,
    )
    assert res["is_estimate"] is True
    p = res["percentiles"]
    assert p["p10"] <= p["p25"] <= p["p50_median"] <= p["p75"] <= p["p90"]
    assert 0.0 <= res["probability_of_target_pct"] <= 100.0
