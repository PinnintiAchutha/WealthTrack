"""Tests for authentication, RBAC, local password reset, profiles, and auth APIs."""

import pytest
from django.urls import reverse

from authentication.models import LocalPasswordResetToken, User
from authentication.services import AuthService, MAX_FAILED_LOGIN_ATTEMPTS
from core.exceptions import WealthTrackError


@pytest.mark.integration
def test_register_user_creates_profile_and_preferences(db):
    user = AuthService.register_user(
        email="newuser@wealthtrack.test",
        username="newuser",
        password="SecurePassword!99",
        full_name="Jane Doe",
        default_currency="EUR",
    )
    assert user.profile.full_name == "Jane Doe"
    assert user.profile.initials == "JD"
    assert user.preferences.default_currency == "EUR"
    assert user.preferences.theme == "light"


@pytest.mark.integration
def test_register_duplicate_email_fails(standard_user):
    with pytest.raises(WealthTrackError) as exc:
        AuthService.register_user(
            email=standard_user.email,
            username="another_name",
            password="SecurePassword!99",
        )
    assert exc.value.code == "email_exists"


@pytest.mark.integration
def test_register_duplicate_username_fails(standard_user):
    with pytest.raises(WealthTrackError) as exc:
        AuthService.register_user(
            email="unique@wealthtrack.test",
            username=standard_user.username,
            password="SecurePassword!99",
        )
    assert exc.value.code == "username_exists"


@pytest.mark.security
def test_authenticate_user_success_and_resets_failures(standard_user):
    standard_user.failed_login_attempts = 2
    standard_user.save()
    authed = AuthService.authenticate_user(standard_user.email, "StrongPassword!123", "127.0.0.1")
    assert authed.id == standard_user.id
    assert authed.failed_login_attempts == 0
    assert authed.last_login_ip == "127.0.0.1"


@pytest.mark.security
def test_account_lockout_after_max_failed_attempts(standard_user):
    for _ in range(MAX_FAILED_LOGIN_ATTEMPTS):
        with pytest.raises(WealthTrackError):
            AuthService.authenticate_user(standard_user.email, "WrongPassword")

    standard_user.refresh_from_db()
    assert standard_user.is_locked is True

    with pytest.raises(WealthTrackError) as exc:
        AuthService.authenticate_user(standard_user.email, "StrongPassword!123")
    assert exc.value.code == "account_locked"


@pytest.mark.integration
def test_local_password_reset_workflow(standard_user):
    token_obj = AuthService.request_local_password_reset(standard_user.email)
    assert token_obj is not None
    assert token_obj.is_valid is True

    AuthService.confirm_local_password_reset(token_obj.token, "NewStrongPassword!456")
    standard_user.refresh_from_db()
    assert standard_user.check_password("NewStrongPassword!456")
    token_obj.refresh_from_db()
    assert token_obj.is_valid is False


@pytest.mark.integration
def test_invalid_reset_token_rejected(db):
    with pytest.raises(WealthTrackError):
        AuthService.confirm_local_password_reset("nonexistent-token", "NewStrongPassword!456")


@pytest.mark.integration
def test_change_password_success_and_wrong_current(standard_user):
    with pytest.raises(WealthTrackError):
        AuthService.change_password(standard_user, "WrongCurrent", "BrandNewPass!123")

    AuthService.change_password(standard_user, "StrongPassword!123", "BrandNewPass!123")
    assert standard_user.check_password("BrandNewPass!123")


@pytest.mark.integration
def test_update_profile_and_preferences(standard_user):
    profile = AuthService.update_profile(standard_user, {"full_name": "Updated Name", "city": "Boston"})
    prefs = AuthService.update_preferences(standard_user, {"theme": "dark", "default_currency": "GBP"})
    assert profile.full_name == "Updated Name"
    assert profile.city == "Boston"
    assert prefs.theme == "dark"
    assert prefs.default_currency == "GBP"


@pytest.mark.integration
@pytest.mark.parametrize("url_name", ["landing", "authentication:login", "authentication:register", "authentication:password_reset_request"])
def test_public_auth_pages_return_200(client, url_name):
    resp = client.get(reverse(url_name))
    assert resp.status_code == 200


@pytest.mark.integration
def test_profile_settings_and_theme_toggle(web_client, standard_user):
    resp = web_client.get(reverse("authentication:profile_settings"))
    assert resp.status_code == 200

    toggle_resp = web_client.post(reverse("authentication:toggle_theme"), HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    assert toggle_resp.status_code == 200
    assert toggle_resp.json()["theme"] == "dark"


@pytest.mark.api
def test_api_register_and_jwt_me_endpoint(db, api_client):
    reg_resp = api_client.post(
        "/api/v1/auth/register/",
        {"email": "api@wealthtrack.test", "username": "apiuser", "password": "ApiPassword!123"},
        format="json",
    )
    assert reg_resp.status_code == 201
    assert reg_resp.data["email"] == "api@wealthtrack.test"

    me_resp = api_client.get("/api/v1/auth/me/")
    assert me_resp.status_code == 200
    assert "profile" in me_resp.data
    assert "preferences" in me_resp.data
