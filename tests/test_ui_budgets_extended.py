import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


@pytest.mark.django_db
def test_budgets_page_renders_rule_50_30_20_and_zero_based(client):
    user = User.objects.create_user(username="uibud", email="uibud@example.com", password="Password123!")
    client.force_login(user)
    resp = client.get(reverse("budgets:list"))
    assert resp.status_code == 200
    body = resp.content.decode("utf-8")
    assert "50/30/20 Rule Analyzer" in body
    assert "Zero-Based Allocator" in body
    assert "/api/v1/budgets/budgets/rule_50_30_20/" in body
