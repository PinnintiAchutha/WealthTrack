"""Database models for Loans and LoanPayments."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from core.models import SoftDeleteModel, UUIDTimeStampedModel
from core.utils import quantize_money
from core.validators import validate_non_negative_decimal, validate_positive_decimal


class Loan(SoftDeleteModel):
    """Represents a personal, home, education, auto, or credit card debt."""

    class LoanType(models.TextChoices):
        PERSONAL = "personal", "Personal Loan"
        HOME = "home", "Home / Mortgage Loan"
        EDUCATION = "education", "Education Loan"
        CREDIT_CARD = "credit_card", "Credit Card Debt"
        AUTO = "auto", "Auto Loan"
        BUSINESS = "business", "Business Loan"
        OTHER = "other", "Other Debt"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAID_OFF = "paid_off", "Paid Off"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="loans",
    )
    name = models.CharField(max_length=150)
    lender = models.CharField(max_length=150, blank=True)
    loan_type = models.CharField(
        max_length=20,
        choices=LoanType.choices,
        default=LoanType.PERSONAL,
        db_index=True,
    )
    principal_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_positive_decimal],
    )
    outstanding_balance = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_non_negative_decimal],
    )
    annual_interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[validate_non_negative_decimal],
    )
    tenure_months = models.PositiveIntegerField(default=12, validators=[MinValueValidator(1)])
    emi_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[validate_non_negative_decimal],
    )
    start_date = models.DateField(default=timezone.localdate)
    next_due_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "wt_loans"
        ordering = ["-status", "name"]
        indexes = [
            models.Index(fields=["user", "status", "loan_type"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_loan_type_display()}: {self.outstanding_balance})"

    @property
    def paid_principal(self) -> Decimal:
        """Total principal repaid so far."""
        return max(Decimal("0.00"), quantize_money(self.principal_amount - self.outstanding_balance))

    @property
    def repayment_progress_pct(self) -> Decimal:
        """Repayment completion percentage."""
        if self.principal_amount <= Decimal("0.00"):
            return Decimal("0.00")
        pct = (self.paid_principal / self.principal_amount) * Decimal("100.00")
        return min(quantize_money(pct), Decimal("100.00"))


class LoanPayment(UUIDTimeStampedModel):
    """Individual loan installment or prepayment record."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="loan_payments",
    )
    loan = models.ForeignKey(
        Loan,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    payment_date = models.DateField(default=timezone.localdate, db_index=True)
    amount_paid = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_positive_decimal],
    )
    principal_component = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"))
    interest_component = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"))
    remaining_balance = models.DecimalField(max_digits=15, decimal_places=2)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "wt_loan_payments"
        ordering = ["-payment_date", "-created_at"]
