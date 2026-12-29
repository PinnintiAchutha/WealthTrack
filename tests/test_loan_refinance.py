"""Tests for LoanRefinanceSimulator."""

from decimal import Decimal

import pytest

from loans.refinance import LoanRefinanceSimulator


@pytest.mark.unit
def test_prepayment_saves_months_and_interest():
    res = LoanRefinanceSimulator.simulate_prepayment(
        outstanding_balance=Decimal("50000.00"),
        annual_interest_rate=Decimal("8.50"),
        remaining_months=60,
        extra_monthly_payment=Decimal("300.00"),
    )
    assert res["months_saved"] > 10
    assert res["interest_saved"] > Decimal("1000.00")


@pytest.mark.unit
def test_refinance_comparison_beneficial_vs_non_beneficial():
    good = LoanRefinanceSimulator.compare_refinance(
        outstanding_balance=Decimal("100000.00"),
        current_rate_pct=Decimal("9.00"),
        remaining_months=120,
        new_rate_pct=Decimal("6.00"),
        new_tenure_months=120,
        closing_costs=Decimal("1500.00"),
    )
    assert good["is_beneficial"] is True
    assert good["monthly_emi_savings"] > Decimal("0.00")
    assert good["break_even_months"] is not None

    bad = LoanRefinanceSimulator.compare_refinance(
        outstanding_balance=Decimal("20000.00"),
        current_rate_pct=Decimal("5.00"),
        remaining_months=24,
        new_rate_pct=Decimal("7.00"),
        new_tenure_months=24,
        closing_costs=Decimal("1000.00"),
    )
    assert bad["is_beneficial"] is False
