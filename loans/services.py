"""Business logic for EMI calculations, amortization schedules, and debt tracking."""

from datetime import date
from decimal import Decimal
from typing import Any

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone

from core.utils import quantize_money

from .models import Loan, LoanPayment


class LoanService:
    """Service layer for EMI math, amortization, and loan payment processing."""

    @staticmethod
    def calculate_emi(
        principal: Decimal,
        annual_interest_rate: Decimal,
        tenure_months: int,
    ) -> Decimal:
        """Calculate standard reducing-balance monthly EMI."""
        p = Decimal(str(principal))
        n = max(1, int(tenure_months))
        annual_rate = Decimal(str(annual_interest_rate))
        if annual_rate <= Decimal("0.00"):
            return quantize_money(p / Decimal(n))

        monthly_rate = (annual_rate / Decimal("100.00")) / Decimal("12")
        r_float = float(monthly_rate)
        p_float = float(p)
        factor = (1 + r_float) ** n
        emi = p_float * r_float * factor / (factor - 1)
        return quantize_money(emi)

    @staticmethod
    def generate_amortization_schedule(
        principal: Decimal,
        annual_interest_rate: Decimal,
        tenure_months: int,
        start_date: date | None = None,
    ) -> list[dict[str, Any]]:
        """Generate a month-by-month amortization schedule."""
        balance = quantize_money(principal)
        emi = LoanService.calculate_emi(principal, annual_interest_rate, tenure_months)
        monthly_rate = (Decimal(str(annual_interest_rate)) / Decimal("100.00")) / Decimal("12")
        ref_date = start_date or timezone.localdate()

        schedule: list[dict[str, Any]] = []
        for month_idx in range(1, tenure_months + 1):
            if balance <= Decimal("0.00"):
                break
            interest = quantize_money(balance * monthly_rate)
            principal_part = quantize_money(min(balance, emi - interest))
            if month_idx == tenure_months:
                principal_part = balance
            payment_total = quantize_money(principal_part + interest)
            balance = quantize_money(max(Decimal("0.00"), balance - principal_part))
            due_date = ref_date + relativedelta(months=month_idx - 1)
            schedule.append(
                {
                    "installment": month_idx,
                    "due_date": due_date.isoformat(),
                    "emi": payment_total,
                    "principal": principal_part,
                    "interest": interest,
                    "remaining_balance": balance,
                }
            )
        return schedule

    @staticmethod
    @transaction.atomic
    def record_payment(
        user,
        loan: Loan,
        amount_paid: Decimal,
        payment_date: date | None = None,
        notes: str = "",
    ) -> LoanPayment:
        """Record a loan payment, split principal vs interest, and update outstanding balance."""
        amt = quantize_money(amount_paid)
        monthly_rate = (loan.annual_interest_rate / Decimal("100.00")) / Decimal("12")
        interest_comp = quantize_money(loan.outstanding_balance * monthly_rate)
        if interest_comp > amt:
            interest_comp = amt
        principal_comp = quantize_money(min(loan.outstanding_balance, amt - interest_comp))
        new_balance = quantize_money(max(Decimal("0.00"), loan.outstanding_balance - principal_comp))

        loan.outstanding_balance = new_balance
        if new_balance == Decimal("0.00"):
            loan.status = Loan.Status.PAID_OFF
            loan.next_due_date = None
        elif loan.next_due_date:
            loan.next_due_date = loan.next_due_date + relativedelta(months=1)
        loan.save(update_fields=["outstanding_balance", "status", "next_due_date", "updated_at"])

        return LoanPayment.objects.create(
            user=user,
            loan=loan,
            payment_date=payment_date or timezone.localdate(),
            amount_paid=amt,
            principal_component=principal_comp,
            interest_component=interest_comp,
            remaining_balance=new_balance,
            notes=notes,
        )

    @staticmethod
    def get_debt_summary(user) -> dict[str, Any]:
        """Aggregate total debt, monthly EMI obligations, and active loan breakdown."""
        loans = list(Loan.objects.filter(user=user))
        active_loans = [ln for ln in loans if ln.status == Loan.Status.ACTIVE]
        total_principal = sum((ln.principal_amount for ln in loans), Decimal("0.00"))
        total_outstanding = sum((ln.outstanding_balance for ln in active_loans), Decimal("0.00"))
        total_monthly_emi = sum((ln.emi_amount for ln in active_loans), Decimal("0.00"))

        return {
            "loan_count": len(loans),
            "active_loan_count": len(active_loans),
            "total_principal": quantize_money(total_principal),
            "total_outstanding": quantize_money(total_outstanding),
            "total_monthly_emi": quantize_money(total_monthly_emi),
            "loans": loans,
        }
