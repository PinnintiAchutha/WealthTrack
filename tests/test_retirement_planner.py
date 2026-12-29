"""Tests for RetirementPlanner."""

from decimal import Decimal

import pytest

from core.retirement_planner import RetirementPlanner


@pytest.mark.unit
def test_fire_targets_calculation():
    targets = RetirementPlanner.calculate_fire_targets(Decimal("40000.00"), Decimal("4.00"))
    assert targets["standard_fire"] == Decimal("1000000.00")
    assert targets["lean_fire"] == Decimal("750000.00")
    assert targets["fat_fire"] == Decimal("1500000.00")


@pytest.mark.unit
def test_project_retirement_corpus_and_drawdown():
    proj = RetirementPlanner.project_retirement_corpus(
        current_age=30,
        retirement_age=60,
        current_corpus=Decimal("50000.00"),
        monthly_investment=Decimal("1000.00"),
    )
    assert proj["years_to_retirement"] == 30
    assert len(proj["yearly_schedule"]) == 30
    assert proj["projected_nominal_corpus"] > proj["projected_real_corpus"]

    drawdown = RetirementPlanner.simulate_drawdown(
        starting_corpus=proj["projected_nominal_corpus"],
        annual_withdrawal=Decimal("40000.00"),
    )
    assert drawdown["survived_full_horizon"] is True
    assert drawdown["years_lasted"] == 40
