import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


@pytest.mark.django_db
def test_reports_page_renders_custom_builder_and_tax_summary(client):
    user = User.objects.create_user(username="uirep", email="uirep@example.com", password="Password123!")
    client.force_login(user)
    resp = client.get(reverse("reports:index"))
    assert resp.status_code == 200
    body = resp.content.decode("utf-8")
    assert "Custom Report Builder" in body
    assert "Annual Tax Summary" in body
    assert "/api/v1/reports/custom/" in body
