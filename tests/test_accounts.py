"""Tests for multi-account management, transfers, net worth, and APIs."""

from decimal import Decimal

import pytest
from django.urls import reverse

from accounts.models import Account, AccountBalanceSnapshot
from accounts.services import AccountService
from core.exceptions import InsufficientFundsError, WealthTrackError


@pytest.mark.integration
@pytest.mark.parametrize("acc_type,balance,expected_liability", [
    (Account.AccountType.CHECKING, Decimal("2500.00"), False),
    (Account.AccountType.SAVINGS, Decimal("10000.00"), False),
    (Account.AccountType.CREDIT_CARD, Decimal("-450.00"), True),
    (Account.AccountType.CASH, Decimal("300.00"), False),
    (Account.AccountType.DIGITAL_WALLET, Decimal("120.00"), False),
])
def test_create_account_and_snapshot(standard_user, acc_type, balance, expected_liability):
    acc = AccountService.create_account(
        standard_user, name=f"Acc-{acc_type}", account_type=acc_type, balance=balance
    )
    assert acc.is_liability is expected_liability
    assert AccountBalanceSnapshot.objects.filter(account=acc).count() == 1


@pytest.mark.integration
def test_transfer_funds_updates_balances(standard_user, checking_account, savings_account):
    transfer = AccountService.transfer_funds(
        standard_user, checking_account, savings_account, Decimal("1250.00"), reference="TX-001"
    )
    checking_account.refresh_from_db()
    savings_account.refresh_from_db()
    assert checking_account.balance == Decimal("3750.00")
    assert savings_account.balance == Decimal("11250.00")
    assert transfer.amount == Decimal("1250.00")


@pytest.mark.integration
def test_transfer_insufficient_funds_raises(standard_user, checking_account, savings_account):
    with pytest.raises(InsufficientFundsError):
        AccountService.transfer_funds(
            standard_user, checking_account, savings_account, Decimal("99999.00")
        )


@pytest.mark.integration
def test_transfer_same_account_raises(standard_user, checking_account):
    with pytest.raises(WealthTrackError):
        AccountService.transfer_funds(
            standard_user, checking_account, checking_account, Decimal("100.00")
        )


@pytest.mark.integration
def test_net_worth_calculation(standard_user, checking_account, savings_account):
    AccountService.create_account(
        standard_user,
        name="Visa Card",
        account_type=Account.AccountType.CREDIT_CARD,
        balance=Decimal("-2000.00"),
        credit_limit=Decimal("8000.00"),
    )
    summary = AccountService.get_account_summary(standard_user)
    assert summary["total_assets"] == Decimal("15000.00")
    assert summary["total_liabilities"] == Decimal("2000.00")
    assert summary["net_worth"] == Decimal("13000.00")


@pytest.mark.integration
def test_account_web_views_and_soft_delete(web_client, checking_account):
    resp = web_client.get(reverse("accounts:list"))
    assert resp.status_code == 200
    assert checking_account.name in resp.content.decode()

    del_resp = web_client.post(reverse("accounts:delete", args=[checking_account.id]))
    assert del_resp.status_code == 302
    assert Account.objects.filter(id=checking_account.id).count() == 0


@pytest.mark.api
def test_account_api_crud_and_isolation(api_client, second_user):
    other_acc = AccountService.create_account(second_user, name="Other User Acc", balance=Decimal("500.00"))
    create_resp = api_client.post(
        "/api/v1/accounts/",
        {"name": "API Checking", "account_type": "checking", "currency": "USD", "balance": "1200.00"},
        format="json",
    )
    assert create_resp.status_code == 201
    list_resp = api_client.get("/api/v1/accounts/")
    assert list_resp.status_code == 200
    ids = [item["id"] for item in list_resp.data["results"]]
    assert str(other_acc.id) not in ids
