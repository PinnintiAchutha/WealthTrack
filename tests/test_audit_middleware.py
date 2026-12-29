"""Tests for AuditActivityMiddleware and AuditService."""

import pytest
from django.urls import reverse

from audit.models import AuditLog, UserActivityLog
from audit.services import AuditService


@pytest.mark.integration
def test_audit_middleware_logs_authenticated_post_requests(web_client, standard_user):
    resp = web_client.post(reverse("authentication:toggle_theme"))
    assert resp.status_code == 302
    assert UserActivityLog.objects.filter(user=standard_user, method="POST").exists()


@pytest.mark.integration
def test_audit_service_logs_action_with_metadata(standard_user):
    entry = AuditService.log_action(
        user=standard_user,
        action=AuditLog.Action.UPDATE,
        entity_type="Account",
        entity_id="acc-123",
        description="Updated account nickname",
        old_values={"name": "Old"},
        new_values={"name": "New"},
        severity=AuditLog.Severity.INFO,
    )
    assert entry.entity_type == "Account"
    assert entry.new_values["name"] == "New"
