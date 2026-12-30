import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


@pytest.mark.django_db
def test_forecasting_page_renders_monte_carlo_and_runway(client):
    user = User.objects.create_user(username="uifore", email="uifore@example.com", password="Password123!")
    client.force_login(user)
    resp = client.get(reverse("forecasting:index"))
    assert resp.status_code == 200
    body = resp.content.decode("utf-8")
    assert "Cash Runway Estimator" in body
    assert "Monte Carlo Wealth Simulation" in body
    assert "/api/v1/forecasting/monte-carlo/" in body
