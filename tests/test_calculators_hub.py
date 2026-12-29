"""Tests for Financial Calculators Hub web view and REST API endpoints."""

import pytest
from django.urls import reverse


@pytest.mark.integration
def test_calculators_hub_get_and_post(web_client):
    url = reverse("core:calculators")
    assert web_client.get(url).status_code == 200
    for calc_type in ("compound", "tax", "fire", "fx"):
        resp = web_client.post(url, {"calc_type": calc_type})
        assert resp.status_code == 200


@pytest.mark.api
def test_calculators_api_endpoints(api_client):
    ci = api_client.post(
        "/api/v1/calculators/compound-interest/",
        {"principal": 5000, "annual_rate_pct": 8, "years": 10, "monthly_contribution": 200},
        format="json",
    )
    assert ci.status_code == 200
    assert float(ci.data["future_value"]) > 5000

    tax = api_client.post(
        "/api/v1/calculators/tax-estimate/",
        {"gross_annual_income": 90000, "regime": "US_SINGLE"},
        format="json",
    )
    assert tax.status_code == 200
    assert tax.data["is_estimate"] is True

    proj = api_client.get("/api/v1/calculators/net-worth-projection/?years=5")
    assert proj.status_code == 200
    assert len(proj.data["scenarios"]["baseline"]) == 5
