"""Django admin registration for transactions and categories."""

from django.contrib import admin

from .models import ExpenseCategory, IncomeCategory, Transaction, TransactionTag


@admin.register(IncomeCategory)
class IncomeCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "income_type", "is_system", "user")
    list_filter = ("income_type", "is_system")


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_essential", "is_system", "user")
    list_filter = ("is_essential", "is_system")


@admin.register(TransactionTag)
class TransactionTagAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "color")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "account", "transaction_type", "amount", "transaction_date")
    list_filter = ("transaction_type", "payment_method", "transaction_date")
    search_fields = ("title", "merchant", "source_name", "description")
