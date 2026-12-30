"""API tests for extended Analytics endpoints."""

import pytest


@pytest.mark.api
def test_analytics_extended_api_endpoints(api_client):
    assert api_client.get("/api/v1/analytics/anomalies/").status_code == 200
    assert api_client.get("/api/v1/analytics/merchants/").status_code == 200
    assert api_client.get("/api/v1/analytics/seasonality/").status_code == 200
