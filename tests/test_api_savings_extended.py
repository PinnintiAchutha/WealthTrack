"""API tests for extended Savings endpoints."""

from decimal import Decimal

import pytest

from savings.models import SavingsGoal


@pytest.mark.api
def test_savings_extended_api_endpoints(api_client, standard_user):
    SavingsGoal.objects.create(user=standard_user, name="EF", target_amount=Decimal("1000.00"))
    alloc = api_client.post("/api/v1/savings/allocate_surplus/", {"monthly_surplus": "300.00"}, format="json")
    assert alloc.status_code == 200
    assert len(alloc.data["allocations"]) == 1
    assert api_client.get("/api/v1/savings/roundup_simulation/?round_to=5").status_code == 200
