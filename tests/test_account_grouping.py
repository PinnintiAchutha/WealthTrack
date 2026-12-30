"""Tests for AccountGroupingService."""

from decimal import Decimal

import pytest

from accounts.grouping import AccountGroupingService
from accounts.models import Account
from accounts.services import AccountService


@pytest.mark.integration
def test_account_grouping_normalizes_currencies(standard_user, checking_account):
    AccountService.create_account(
        standard_user, name="Euro Savings", account_type=Account.AccountType.SAVINGS,
        currency="EUR", balance=Decimal("920.00")
    )
    grouped = AccountGroupingService.get_grouped_accounts(standard_user, target_currency="USD")
    assert "Liquid Cash" in grouped["groups"]
    assert grouped["groups"]["Liquid Cash"]["subtotal"] == Decimal("6000.00")
