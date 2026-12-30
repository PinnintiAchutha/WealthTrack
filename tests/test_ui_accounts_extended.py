import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


@pytest.mark.django_db
def test_accounts_page_renders_credit_and_grouping_widgets(client):
    user = User.objects.create_user(username="uiacc", email="uiacc@example.com", password="Password123!")
    client.force_login(user)
    resp = client.get(reverse("accounts:list"))
    assert resp.status_code == 200
    body = resp.content.decode("utf-8")
    assert "Credit Utilization" in body
    assert "Grouped Summary" in body
    assert "/api/v1/accounts/accounts/credit_utilization/" in body
