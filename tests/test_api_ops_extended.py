"""API tests for extended Dashboard, Notifications, and Admin endpoints."""

import pytest
from rest_framework.test import APIClient


@pytest.mark.api
def test_ops_extended_api_endpoints(api_client, admin_user):
    assert api_client.get("/api/v1/dashboard/waterfall/").status_code == 200
    assert api_client.get("/api/v1/notifications/digest/?days=7").status_code == 200
    assert api_client.get("/api/v1/admin/diagnostics/").status_code == 403

    admin_client = APIClient()
    admin_client.force_authenticate(user=admin_user)
    diag = admin_client.get("/api/v1/admin/diagnostics/")
    assert diag.status_code == 200
    assert diag.data["pending_migrations"] == 0
