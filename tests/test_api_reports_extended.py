"""API tests for extended Reports endpoints."""

import pytest


@pytest.mark.api
def test_reports_extended_api_endpoints(api_client):
    assert api_client.get("/api/v1/reports/custom/?group_by=payment_method").status_code == 200
    tax = api_client.get("/api/v1/reports/tax-summary/?year=2026")
    assert tax.status_code == 200
    assert tax.data["is_estimate"] is True
