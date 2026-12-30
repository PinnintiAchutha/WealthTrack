"""API tests for extended Loans endpoints."""

from decimal import Decimal

import pytest

from loans.models import Loan


@pytest.mark.api
def test_loans_extended_api_endpoints(api_client, standard_user):
    ln = Loan.objects.create(
        user=standard_user, name="Auto", principal_amount=Decimal("20000"),
        outstanding_balance=Decimal("15000"), annual_interest_rate=Decimal("7.5"), tenure_months=36
    )
    assert api_client.post(f"/api/v1/loans/{ln.id}/prepayment_simulation/", {"extra_monthly_payment": 200}, format="json").status_code == 200
    assert api_client.post(f"/api/v1/loans/{ln.id}/refinance_comparison/", {"new_rate_pct": 5.0, "new_tenure_months": 36, "closing_costs": 500}, format="json").status_code == 200
    assert api_client.post("/api/v1/loans/credit_card_payoff/", {"balance": 3000, "apr_pct": 21, "fixed_monthly_payment": 200}, format="json").status_code == 200
