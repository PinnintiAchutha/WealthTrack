"""Tests for Investment Portfolio Tracking and Debt/Loan Management."""

from decimal import Decimal

import pytest
from django.urls import reverse

from core.exceptions import WealthTrackError
from investments.models import Investment, InvestmentTransaction
from investments.services import InvestmentService
from loans.models import Loan
from loans.services import LoanService


@pytest.mark.integration
def test_investment_buy_sell_cost_basis_and_pnl(standard_user):
    inv = Investment.objects.create(
        user=standard_user,
        name="Tech ETF",
        symbol_or_code="TECH",
        asset_class=Investment.AssetClass.ETF,
    )
    InvestmentService.record_transaction(
        standard_user, inv, InvestmentTransaction.ActionType.BUY, Decimal("10"), Decimal("100.00")
    )
    InvestmentService.record_transaction(
        standard_user, inv, InvestmentTransaction.ActionType.BUY, Decimal("10"), Decimal("120.00")
    )
    inv.refresh_from_db()
    assert inv.quantity == Decimal("20.0000")
    assert inv.average_buy_price == Decimal("110.0000")

    InvestmentService.update_manual_valuation(inv, Decimal("135.00"))
    assert inv.cost_basis == Decimal("2200.00")
    assert inv.current_value == Decimal("2700.00")
    assert inv.unrealized_pnl == Decimal("500.00")

    with pytest.raises(WealthTrackError):
        InvestmentService.record_transaction(
            standard_user, inv, InvestmentTransaction.ActionType.SELL, Decimal("50"), Decimal("135.00")
        )


@pytest.mark.unit
@pytest.mark.parametrize("principal,rate,months,expected_emi", [
    (Decimal("12000.00"), Decimal("0.00"), 12, Decimal("1000.00")),
    (Decimal("100000.00"), Decimal("12.00"), 12, Decimal("8884.88")),
    (Decimal("25000.00"), Decimal("6.50"), 48, Decimal("592.87")),
])
def test_loan_emi_calculation(principal, rate, months, expected_emi):
    assert LoanService.calculate_emi(principal, rate, months) == expected_emi


@pytest.mark.unit
def test_amortization_schedule_reduces_to_zero():
    schedule = LoanService.generate_amortization_schedule(Decimal("10000.00"), Decimal("8.00"), 12)
    assert len(schedule) == 12
    assert schedule[-1]["remaining_balance"] == Decimal("0.00")
    total_principal = sum(row["principal"] for row in schedule)
    assert total_principal == Decimal("10000.00")


@pytest.mark.integration
def test_loan_payment_and_payoff(standard_user):
    emi = LoanService.calculate_emi(Decimal("1000.00"), Decimal("12.00"), 12)
    loan = Loan.objects.create(
        user=standard_user,
        name="Personal Loan",
        loan_type=Loan.LoanType.PERSONAL,
        principal_amount=Decimal("1000.00"),
        outstanding_balance=Decimal("1000.00"),
        annual_interest_rate=Decimal("12.00"),
        tenure_months=12,
        emi_amount=emi,
    )
    payment = LoanService.record_payment(standard_user, loan, Decimal("1010.00"), notes="Full payoff")
    loan.refresh_from_db()
    assert payment.interest_component == Decimal("10.00")
    assert payment.principal_component == Decimal("1000.00")
    assert loan.outstanding_balance == Decimal("0.00")
    assert loan.status == Loan.Status.PAID_OFF


@pytest.mark.integration
@pytest.mark.parametrize("url_name", ["investments:list", "loans:list"])
def test_wealth_and_debt_pages_render_200(web_client, url_name):
    resp = web_client.get(reverse(url_name))
    assert resp.status_code == 200
