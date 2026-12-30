"""API tests for extended Accounts endpoints."""

import pytest


@pytest.mark.api
def test_accounts_extended_api_endpoints(api_client, checking_account):
    assert api_client.get("/api/v1/accounts/credit_utilization/").status_code == 200
    assert api_client.get("/api/v1/accounts/grouped/?currency=EUR").status_code == 200
    rec = api_client.post(
        f"/api/v1/accounts/{checking_account.id}/reconcile/",
        {"lines": [], "statement_ending_balance": "5000.00"},
        format="json",
    )
    assert rec.status_code == 200
    assert rec.data["is_reconciled"] is True
