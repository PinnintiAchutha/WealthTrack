"""Business logic for multi-account management, transfers, and net worth."""

import logging
from datetime import date
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from core.exceptions import InsufficientFundsError, WealthTrackError
from core.utils import quantize_money

from .models import Account, AccountBalanceSnapshot, AccountTransfer

logger = logging.getLogger("wealthtrack")


class AccountService:
    """Service layer for financial accounts and transfers."""

    @staticmethod
    @transaction.atomic
    def create_account(user, **kwargs: Any) -> Account:
        """Create a new account and record its initial balance snapshot."""
        account = Account.objects.create(user=user, **kwargs)
        AccountBalanceSnapshot.objects.update_or_create(
            account=account,
            snapshot_date=timezone.localdate(),
            defaults={"balance": account.balance},
        )
        logger.info("Created account '%s' for user %s", account.name, user.email)
        return account

    @staticmethod
    @transaction.atomic
    def adjust_balance(account: Account, delta: Decimal) -> Account:
        """Atomically adjust an account balance and refresh today's snapshot."""
        locked = Account.objects.select_for_update().get(pk=account.pk)
        locked.balance = quantize_money(locked.balance + Decimal(delta))
        locked.save(update_fields=["balance", "updated_at"])
        AccountBalanceSnapshot.objects.update_or_create(
            account=locked,
            snapshot_date=timezone.localdate(),
            defaults={"balance": locked.balance},
        )
        return locked

    @staticmethod
    @transaction.atomic
    def transfer_funds(
        user,
        from_account: Account,
        to_account: Account,
        amount: Decimal,
        transfer_date: date | None = None,
        reference: str = "",
        notes: str = "",
        allow_overdraft: bool = False,
    ) -> AccountTransfer:
        """Transfer funds atomically between two accounts owned by the user."""
        if from_account.pk == to_account.pk:
            raise WealthTrackError("Source and destination accounts must be different.", code="same_account_transfer")
        if from_account.user_id != user.id or to_account.user_id != user.id:
            raise WealthTrackError("Both accounts must belong to the authenticated user.", code="ownership_error")

        amount_dec = quantize_money(amount)
        if amount_dec <= Decimal("0.00"):
            raise WealthTrackError("Transfer amount must be positive.", code="invalid_amount")

        src = Account.objects.select_for_update().get(pk=from_account.pk)
        dst = Account.objects.select_for_update().get(pk=to_account.pk)

        if not allow_overdraft and not src.is_liability and src.balance < amount_dec:
            raise InsufficientFundsError(
                f"Insufficient balance in '{src.name}'. Available: {src.balance}."
            )

        src.balance = quantize_money(src.balance - amount_dec)
        dst.balance = quantize_money(dst.balance + amount_dec)
        src.save(update_fields=["balance", "updated_at"])
        dst.save(update_fields=["balance", "updated_at"])

        today = transfer_date or timezone.localdate()
        AccountBalanceSnapshot.objects.update_or_create(
            account=src, snapshot_date=today, defaults={"balance": src.balance}
        )
        AccountBalanceSnapshot.objects.update_or_create(
            account=dst, snapshot_date=today, defaults={"balance": dst.balance}
        )

        transfer = AccountTransfer.objects.create(
            user=user,
            from_account=src,
            to_account=dst,
            amount=amount_dec,
            transfer_date=today,
            reference=reference,
            notes=notes,
        )
        logger.info("Transferred %s from %s to %s", amount_dec, src.name, dst.name)
        return transfer

    @staticmethod
    def get_account_summary(user) -> dict[str, Any]:
        """Compute total assets, liabilities, and net worth across active accounts."""
        qs = Account.objects.filter(user=user, is_active=True)
        assets = Decimal("0.00")
        liabilities = Decimal("0.00")

        for acc in qs:
            if not acc.include_in_net_worth:
                continue
            if acc.is_liability:
                liabilities += abs(acc.balance)
            elif acc.balance >= Decimal("0.00"):
                assets += acc.balance
            else:
                liabilities += abs(acc.balance)

        total_balance = qs.aggregate(total=Sum("balance"))["total"] or Decimal("0.00")
        return {
            "account_count": qs.count(),
            "total_assets": quantize_money(assets),
            "total_liabilities": quantize_money(liabilities),
            "net_worth": quantize_money(assets - liabilities),
            "total_balance": quantize_money(total_balance),
        }
