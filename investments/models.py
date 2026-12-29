"""Database models for Investment portfolio, transactions, and manual valuations."""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import SoftDeleteModel, UUIDTimeStampedModel
from core.utils import quantize_money
from core.validators import validate_non_negative_decimal, validate_positive_decimal


class Investment(SoftDeleteModel):
    """Represents a user's holding in stocks, mutual funds, fixed deposits, or gold."""

    class AssetClass(models.TextChoices):
        STOCK = "stock", "Stocks / Equities"
        MUTUAL_FUND = "mutual_fund", "Mutual Funds"
        FIXED_DEPOSIT = "fixed_deposit", "Fixed Deposit"
        GOLD = "gold", "Gold"
        ETF = "etf", "ETF"
        BOND = "bond", "Bonds"
        OTHER = "other", "Other"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="investments",
    )
    name = models.CharField(max_length=150)
    symbol_or_code = models.CharField(max_length=30, blank=True, db_index=True)
    asset_class = models.CharField(
        max_length=20,
        choices=AssetClass.choices,
        default=AssetClass.STOCK,
        db_index=True,
    )
    quantity = models.DecimalField(
        max_digits=16,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[validate_non_negative_decimal],
    )
    average_buy_price = models.DecimalField(
        max_digits=15,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[validate_non_negative_decimal],
    )
    current_manual_price = models.DecimalField(
        max_digits=15,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[validate_non_negative_decimal],
        help_text="Manually entered valuation price per unit (no live market feed).",
    )
    interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[validate_non_negative_decimal],
    )
    maturity_date = models.DateField(null=True, blank=True)
    last_valuation_date = models.DateField(default=timezone.localdate)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "wt_investments"
        ordering = ["asset_class", "name"]
        indexes = [
            models.Index(fields=["user", "asset_class"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_asset_class_display()})"

    @property
    def cost_basis(self) -> Decimal:
        """Total invested cost basis."""
        return quantize_money(self.quantity * self.average_buy_price)

    @property
    def current_value(self) -> Decimal:
        """Total current valuation based on manually entered price."""
        return quantize_money(self.quantity * self.current_manual_price)

    @property
    def unrealized_pnl(self) -> Decimal:
        """Unrealized profit or loss."""
        return quantize_money(self.current_value - self.cost_basis)

    @property
    def return_pct(self) -> Decimal:
        """Percentage return on cost basis."""
        if self.cost_basis <= Decimal("0.00"):
            return Decimal("0.00")
        return quantize_money((self.unrealized_pnl / self.cost_basis) * Decimal("100.00"))


class InvestmentTransaction(UUIDTimeStampedModel):
    """Purchase, sale, dividend, or interest history for an Investment."""

    class ActionType(models.TextChoices):
        BUY = "buy", "Buy"
        SELL = "sell", "Sell"
        DIVIDEND = "dividend", "Dividend"
        INTEREST = "interest", "Interest"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="investment_transactions",
    )
    investment = models.ForeignKey(
        Investment,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    action_type = models.CharField(max_length=15, choices=ActionType.choices, default=ActionType.BUY)
    quantity = models.DecimalField(
        max_digits=16,
        decimal_places=4,
        validators=[validate_non_negative_decimal],
    )
    price_per_unit = models.DecimalField(
        max_digits=15,
        decimal_places=4,
        validators=[validate_positive_decimal],
    )
    fees = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[validate_non_negative_decimal],
    )
    transaction_date = models.DateField(default=timezone.localdate, db_index=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "wt_investment_transactions"
        ordering = ["-transaction_date", "-created_at"]

    @property
    def total_amount(self) -> Decimal:
        return quantize_money((self.quantity * self.price_per_unit) + self.fees)


class PortfolioValuationSnapshot(UUIDTimeStampedModel):
    """Historical manual portfolio valuation snapshot."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="portfolio_snapshots",
    )
    snapshot_date = models.DateField(default=timezone.localdate, db_index=True)
    total_cost_basis = models.DecimalField(max_digits=16, decimal_places=2)
    total_value = models.DecimalField(max_digits=16, decimal_places=2)

    class Meta:
        db_table = "wt_portfolio_snapshots"
        ordering = ["-snapshot_date"]
