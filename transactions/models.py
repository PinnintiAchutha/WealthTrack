"""Normalized models for IncomeCategories, ExpenseCategories, Tags, and Transactions."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.models import Account
from core.models import SoftDeleteModel, UUIDTimeStampedModel
from core.validators import validate_positive_decimal


class IncomeCategory(UUIDTimeStampedModel):
    """Categorizes income sources (Salary, Freelance, Business, Rental, Other)."""

    class IncomeStreamType(models.TextChoices):
        SALARY = "salary", "Salary"
        FREELANCE = "freelance", "Freelance"
        BUSINESS = "business", "Business"
        RENTAL = "rental", "Rental"
        DIVIDEND = "dividend", "Dividend / Interest"
        OTHER = "other", "Other"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="income_categories",
    )
    name = models.CharField(max_length=100)
    income_type = models.CharField(
        max_length=20,
        choices=IncomeStreamType.choices,
        default=IncomeStreamType.OTHER,
    )
    icon = models.CharField(max_length=50, default="bi-cash-coin")
    color = models.CharField(max_length=7, default="#16a34a")
    is_system = models.BooleanField(default=False)

    class Meta:
        db_table = "wt_income_categories"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                name="unique_income_category_per_user",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class ExpenseCategory(UUIDTimeStampedModel):
    """Categorizes expenses with custom user categories and system defaults."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="expense_categories",
    )
    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, default="bi-bag")
    color = models.CharField(max_length=7, default="#dc2626")
    is_essential = models.BooleanField(default=False)
    is_system = models.BooleanField(default=False)

    class Meta:
        db_table = "wt_expense_categories"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                name="unique_expense_category_per_user",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class TransactionTag(UUIDTimeStampedModel):
    """User-defined tag for flexible cross-category transaction grouping."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transaction_tags",
    )
    name = models.CharField(max_length=50)
    color = models.CharField(max_length=7, default="#64748b")

    class Meta:
        db_table = "wt_transaction_tags"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                name="unique_tag_per_user",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Transaction(SoftDeleteModel):
    """Unified ledger entry representing an income or expense transaction."""

    class TransactionType(models.TextChoices):
        INCOME = "income", "Income"
        EXPENSE = "expense", "Expense"

    class PaymentMethod(models.TextChoices):
        BANK_TRANSFER = "bank_transfer", "Bank Transfer"
        DEBIT_CARD = "debit_card", "Debit Card"
        CREDIT_CARD = "credit_card", "Credit Card"
        CASH = "cash", "Cash"
        UPI_DIGITAL = "upi_digital", "Digital Wallet / UPI"
        CHECK = "check", "Check"
        OTHER = "other", "Other"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="transactions",
    )
    transaction_type = models.CharField(
        max_length=10,
        choices=TransactionType.choices,
        db_index=True,
    )
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_positive_decimal],
    )
    transaction_date = models.DateField(default=timezone.localdate, db_index=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    income_category = models.ForeignKey(
        IncomeCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    expense_category = models.ForeignKey(
        ExpenseCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.BANK_TRANSFER,
    )
    merchant = models.CharField(max_length=150, blank=True, db_index=True)
    source_name = models.CharField(max_length=150, blank=True)
    reference_number = models.CharField(max_length=100, blank=True)
    tags = models.ManyToManyField(TransactionTag, blank=True, related_name="transactions")
    is_recurring_instance = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "wt_transactions"
        ordering = ["-transaction_date", "-created_at"]
        indexes = [
            models.Index(fields=["user", "transaction_type", "transaction_date"]),
            models.Index(fields=["user", "transaction_date"]),
            models.Index(fields=["user", "expense_category", "transaction_date"]),
            models.Index(fields=["user", "income_category", "transaction_date"]),
            models.Index(fields=["merchant"]),
        ]

    def __str__(self) -> str:
        sign = "+" if self.transaction_type == self.TransactionType.INCOME else "-"
        return f"{self.title} ({sign}{self.amount} on {self.transaction_date})"

    @property
    def category_name(self) -> str:
        """Return resolved category name regardless of transaction type."""
        if self.transaction_type == self.TransactionType.INCOME and self.income_category:
            return self.income_category.name
        if self.transaction_type == self.TransactionType.EXPENSE and self.expense_category:
            return self.expense_category.name
        return "Uncategorized"
