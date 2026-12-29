"""Database models for multi-account management and balance history."""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import SoftDeleteModel, UUIDTimeStampedModel
from core.validators import (
    validate_currency_code,
    validate_non_negative_decimal,
    validate_positive_decimal,
)


class Account(SoftDeleteModel):
    """Represents a user's financial account (bank, cash, credit card, wallet, etc.)."""

    class AccountType(models.TextChoices):
        CHECKING = "checking", "Checking Account"
        SAVINGS = "savings", "Savings Account"
        CREDIT_CARD = "credit_card", "Credit Card"
        CASH = "cash", "Cash Wallet"
        INVESTMENT = "investment", "Brokerage / Investment"
        DIGITAL_WALLET = "digital_wallet", "Digital Wallet"
        OTHER = "other", "Other"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="accounts",
    )
    name = models.CharField(max_length=120)
    institution = models.CharField(max_length=120, blank=True)
    account_number_last4 = models.CharField(max_length=4, blank=True)
    account_type = models.CharField(
        max_length=20,
        choices=AccountType.choices,
        default=AccountType.CHECKING,
        db_index=True,
    )
    currency = models.CharField(
        max_length=10,
        default="USD",
        validators=[validate_currency_code],
    )
    balance = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    credit_limit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[validate_non_negative_decimal],
    )
    interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[validate_non_negative_decimal],
    )
    is_active = models.BooleanField(default=True, db_index=True)
    include_in_net_worth = models.BooleanField(default=True)
    color = models.CharField(max_length=7, default="#2563eb")
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "wt_accounts"
        ordering = ["-is_active", "name"]
        indexes = [
            models.Index(fields=["user", "is_active", "is_deleted"]),
            models.Index(fields=["user", "account_type"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                condition=models.Q(is_deleted=False),
                name="unique_active_account_name_per_user",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_account_type_display()})"

    @property
    def is_liability(self) -> bool:
        """Credit cards represent liabilities when balance is owed."""
        return self.account_type == self.AccountType.CREDIT_CARD

    @property
    def available_credit(self) -> Decimal:
        """Compute remaining credit for credit card accounts."""
        if not self.is_liability:
            return Decimal("0.00")
        return max(Decimal("0.00"), self.credit_limit - abs(self.balance))


class AccountBalanceSnapshot(UUIDTimeStampedModel):
    """Daily or periodic balance snapshot for net worth trend reporting."""

    account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="balance_snapshots",
    )
    snapshot_date = models.DateField(default=timezone.localdate, db_index=True)
    balance = models.DecimalField(max_digits=15, decimal_places=2)

    class Meta:
        db_table = "wt_account_balance_snapshots"
        ordering = ["-snapshot_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["account", "snapshot_date"],
                name="unique_snapshot_per_account_date",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.account.name} @ {self.snapshot_date}: {self.balance}"


class AccountTransfer(UUIDTimeStampedModel):
    """Tracks internal fund transfers between two accounts owned by the same user."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="account_transfers",
    )
    from_account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="outgoing_transfers",
    )
    to_account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="incoming_transfers",
    )
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_positive_decimal],
    )
    transfer_date = models.DateField(default=timezone.localdate, db_index=True)
    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "wt_account_transfers"
        ordering = ["-transfer_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.from_account.name} -> {self.to_account.name}: {self.amount}"
