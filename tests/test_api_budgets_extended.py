"""API tests for extended Budgets endpoints."""

from decimal import Decimal

import pytest

from budgets.models import Budget


@pytest.mark.api
def test_budgets_extended_api_endpoints(api_client, standard_user):
    b = Budget.objects.create(user=standard_user, name="Food", limit_amount=Decimal("400.00"), rollover_enabled=True)
    assert api_client.get("/api/v1/budgets/rule_50_30_20/").status_code == 200
    assert api_client.get(f"/api/v1/budgets/{b.id}/rollover/").status_code == 200
    zb = api_client.post(
        "/api/v1/budgets/zero_based/",
        {"monthly_income": 3000, "allocations": [{"name": "Rent", "bucket": "expenses", "amount": 3000}]},
        format="json",
    )
    assert zb.status_code == 200
    assert zb.data["is_zero_based_balanced"] is True
