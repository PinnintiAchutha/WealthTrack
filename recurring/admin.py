"""Django admin registration for recurring transactions."""

from django.contrib import admin

from .models import RecurringExecutionLog, RecurringTransaction


@admin.register(RecurringTransaction)
class RecurringTransactionAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "transaction_type", "amount", "frequency", "next_run_date", "is_active")
    list_filter = ("frequency", "transaction_type", "is_subscription", "is_active")


@admin.register(RecurringExecutionLog)
class RecurringExecutionLogAdmin(admin.ModelAdmin):
    list_display = ("recurring", "executed_for_date", "status", "created_at")
