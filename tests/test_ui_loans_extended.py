import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


@pytest.mark.django_db
def test_loans_page_renders_credit_card_payoff_simulator(client):
    user = User.objects.create_user(username="uiloan", email="uiloan@example.com", password="Password123!")
    client.force_login(user)
    resp = client.get(reverse("loans:list"))
    assert resp.status_code == 200
    body = resp.content.decode("utf-8")
    assert "Credit Card Payoff Simulator" in body
    assert "/api/v1/loans/loans/credit_card_payoff/" in body
