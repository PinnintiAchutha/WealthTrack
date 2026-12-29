"""Comprehensive parametrized tests for local financial calculators."""

from decimal import Decimal

import pytest

from core.calculators import FinancialCalculators


@pytest.mark.unit
@pytest.mark.parametrize("principal,rate,years,monthly,min_expected_fv", [
    (Decimal("1000.00"), Decimal("0.00"), 5, Decimal("0.00"), Decimal("1000.00")),
    (Decimal("1000.00"), Decimal("10.00"), 1, Decimal("0.00"), Decimal("1100.00")),
    (Decimal("5000.00"), Decimal("7.00"), 10, Decimal("200.00"), Decimal("40000.00")),
    (Decimal("0.00"), Decimal("8.00"), 5, Decimal("500.00"), Decimal("35000.00")),
    (Decimal("10000.00"), Decimal("12.00"), 20, Decimal("0.00"), Decimal("100000.00")),
])
def test_compound_interest_calculator(principal, rate, years, monthly, min_expected_fv):
    res = FinancialCalculators.compound_interest(principal, rate, years, monthly_contribution=monthly)
    assert res["future_value"] >= min_expected_fv
    assert res["interest_earned"] == res["future_value"] - res["total_contributed"]


@pytest.mark.unit
@pytest.mark.parametrize("rate,expected_years", [
    (Decimal("6.00"), Decimal("12.00")),
    (Decimal("8.00"), Decimal("9.00")),
    (Decimal("9.00"), Decimal("8.00")),
    (Decimal("12.00"), Decimal("6.00")),
    (Decimal("0.00"), Decimal("0.00")),
])
def test_rule_of_72(rate, expected_years):
    assert FinancialCalculators.rule_of_72(rate) == expected_years


@pytest.mark.unit
def test_avalanche_saves_more_or_equal_interest_than_snowball():
    debts = [
        {"name": "Card A", "balance": 2000, "annual_rate_pct": 22.0, "min_payment": 60},
        {"name": "Loan B", "balance": 1500, "annual_rate_pct": 6.0, "min_payment": 50},
    ]
    avalanche = FinancialCalculators.debt_payoff_simulation(debts, Decimal("150.00"), strategy="avalanche")
    snowball = FinancialCalculators.debt_payoff_simulation(debts, Decimal("150.00"), strategy="snowball")
    assert avalanche["total_interest_paid"] <= snowball["total_interest_paid"]
    assert avalanche["months"] > 0


@pytest.mark.unit
@pytest.mark.parametrize("cur,target,dep,rate,expected_gt_zero", [
    (Decimal("1000"), Decimal("1000"), Decimal("100"), Decimal("0"), False),
    (Decimal("0"), Decimal("1200"), Decimal("100"), Decimal("0"), True),
    (Decimal("500"), Decimal("5000"), Decimal("250"), Decimal("4.5"), True),
])
def test_savings_time_to_goal(cur, target, dep, rate, expected_gt_zero):
    months = FinancialCalculators.savings_time_to_goal(cur, target, dep, rate)
    if expected_gt_zero:
        assert months > 0
    else:
        assert months == 0
