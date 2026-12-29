"""Django admin registration for loans."""

from django.contrib import admin

from .models import Loan, LoanPayment


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "loan_type", "principal_amount", "outstanding_balance", "emi_amount", "status")
    list_filter = ("loan_type", "status")


@admin.register(LoanPayment)
class LoanPaymentAdmin(admin.ModelAdmin):
    list_display = ("loan", "payment_date", "amount_paid", "principal_component", "interest_component")
