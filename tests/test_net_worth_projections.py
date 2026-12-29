"""Tests for NetWorthProjectionEngine."""

from decimal import Decimal

import pytest

from core.net_worth_projections import NetWorthProjectionEngine


@pytest.mark.unit
def test_multi_scenario_net_worth_projections():
    res = NetWorthProjectionEngine.project_all_scenarios(
        starting_assets=Decimal("50000.00"),
        starting_liabilities=Decimal("20000.00"),
        monthly_savings_addition=Decimal("1000.00"),
        monthly_debt_paydown=Decimal("500.00"),
        years=5,
    )
    assert res["is_estimate"] is True
    assert len(res["scenarios"]["baseline"]) == 5
    cons_end = res["scenarios"]["conservative"][-1]["projected_net_worth"]
    base_end = res["scenarios"]["baseline"][-1]["projected_net_worth"]
    opt_end = res["scenarios"]["optimistic"][-1]["projected_net_worth"]
    assert cons_end < base_end < opt_end
    assert res["scenarios"]["baseline"][-1]["projected_liabilities"] == Decimal("0.00")
