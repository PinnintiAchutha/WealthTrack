"""API tests for extended Forecasting endpoints."""

import pytest


@pytest.mark.api
def test_forecasting_extended_api_endpoints(api_client):
    mc = api_client.post("/api/v1/forecasting/monte-carlo/", {"initial_wealth": 10000, "monthly_contribution": 500, "years": 5}, format="json")
    assert mc.status_code == 200
    assert mc.data["is_estimate"] is True

    rw = api_client.post("/api/v1/forecasting/cash-runway/", {"monthly_essential": 2000, "monthly_discretionary": 500, "monthly_income": 4000}, format="json")
    assert rw.status_code == 200
    assert rw.data["is_estimate"] is True
