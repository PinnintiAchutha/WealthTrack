"""Tests for SessionSecurityService."""

from datetime import timedelta

import pytest
from django.utils import timezone

from authentication.session_service import SessionSecurityService


@pytest.mark.security
def test_unlock_user_account_and_posture(standard_user):
    standard_user.failed_login_attempts = 5
    standard_user.locked_until = timezone.now() + timedelta(minutes=15)
    standard_user.save()

    posture = SessionSecurityService.get_security_posture(standard_user)
    assert posture["is_locked"] is True

    SessionSecurityService.unlock_user_account(standard_user)
    standard_user.refresh_from_db()
    assert standard_user.is_locked is False
    assert standard_user.failed_login_attempts == 0
