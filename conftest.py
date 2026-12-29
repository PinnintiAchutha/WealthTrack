"""Shared Pytest fixtures for WealthTrack test suite."""

from decimal import Decimal

import pytest
from django.core.management import call_command
from django.test import Client
from rest_framework.test import APIClient

from accounts.models import Account
from accounts.services import AccountService
from authentication.models import User


@pytest.fixture
def seeded_categories(db):
    """Ensure system income and expense categories are seeded."""
    call_command("seed_categories")


@pytest.fixture
def standard_user(db) -> User:
    """Create a standard WealthTrack user."""
    return User.objects.create_user(
        email="user@wealthtrack.test",
        username="testuser",
        password="StrongPassword!123",
    )


@pytest.fixture
def second_user(db) -> User:
    """Create a second standard user for isolation/security tests."""
    return User.objects.create_user(
        email="other@wealthtrack.test",
        username="otheruser",
        password="StrongPassword!123",
    )


@pytest.fixture
def admin_user(db) -> User:
    """Create an admin WealthTrack user."""
    return User.objects.create_superuser(
        email="admin@wealthtrack.test",
        username="adminuser",
        password="AdminPassword!123",
    )


@pytest.fixture
def advisor_user(db) -> User:
    """Create a financial advisor user."""
    return User.objects.create_user(
        email="advisor@wealthtrack.test",
        username="advisoruser",
        password="AdvisorPassword!123",
        role=User.Role.ADVISOR,
    )


@pytest.fixture
def web_client(standard_user: User) -> Client:
    """Authenticated Django test client."""
    client = Client()
    client.force_login(standard_user)
    return client


@pytest.fixture
def admin_web_client(admin_user: User) -> Client:
    """Authenticated admin Django test client."""
    client = Client()
    client.force_login(admin_user)
    return client


@pytest.fixture
def api_client(standard_user: User) -> APIClient:
    """Authenticated DRF APIClient."""
    client = APIClient()
    client.force_authenticate(user=standard_user)
    return client


@pytest.fixture
def checking_account(standard_user: User) -> Account:
    """Create a default checking account."""
    return AccountService.create_account(
        standard_user,
        name="Checking",
        institution="Test Bank",
        account_type=Account.AccountType.CHECKING,
        balance=Decimal("5000.00"),
    )


@pytest.fixture
def savings_account(standard_user: User) -> Account:
    """Create a default savings account."""
    return AccountService.create_account(
        standard_user,
        name="Savings",
        institution="Test Bank",
        account_type=Account.AccountType.SAVINGS,
        balance=Decimal("10000.00"),
    )
