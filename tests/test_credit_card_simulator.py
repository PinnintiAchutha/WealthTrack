"""Tests for CreditCardPayoffSimulator."""

from decimal import Decimal

import pytest

from loans.credit_card_simulator import CreditCardPayoffSimulator


@pytest.mark.unit
def test_credit_card_fixed_payment_saves_years_and_interest():
    res = CreditCardPayoffSimulator.simulate_payoff(
        balance=Decimal("5000.00"),
        apr_pct=Decimal("22.00"),
        fixed_monthly_payment=Decimal("250.00"),
    )
    assert res["fixed_payment_months"] < res["minimum_payment_months"]
    assert res["interest_saved"] > Decimal("1000.00")
