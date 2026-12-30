"""API tests for extended Investments endpoints."""

from decimal import Decimal

import pytest

from investments.models import Investment


@pytest.mark.api
def test_investments_extended_api_endpoints(api_client, standard_user):
    inv = Investment.objects.create(
        user=standard_user, name="Index", asset_class=Investment.AssetClass.ETF,
        quantity=Decimal("10"), average_buy_price=Decimal("100"), current_manual_price=Decimal("120")
    )
    assert api_client.get("/api/v1/investments/dividends/").status_code == 200
    assert api_client.get(f"/api/v1/investments/{inv.id}/realized_gains/").status_code == 200
    reb = api_client.post(
        "/api/v1/investments/rebalance/",
        {"target_weights": {"ETF": 100}},
        format="json",
    )
    assert reb.status_code == 200
