"""Django admin registration for accounts models."""

from django.contrib import admin

from .models import Account, AccountBalanceSnapshot, AccountTransfer


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    """Admin configuration for Account."""

    list_display = ("name", "user", "account_type", "currency", "balance", "is_active")
    list_filter = ("account_type", "currency", "is_active")
    search_fields = ("name", "institution", "user__email")


@admin.register(AccountBalanceSnapshot)
class AccountBalanceSnapshotAdmin(admin.ModelAdmin):
    """Admin configuration for AccountBalanceSnapshot."""

    list_display = ("account", "snapshot_date", "balance")
    list_filter = ("snapshot_date",)


@admin.register(AccountTransfer)
class AccountTransferAdmin(admin.ModelAdmin):
    """Admin configuration for AccountTransfer."""

    list_display = ("user", "from_account", "to_account", "amount", "transfer_date")
    list_filter = ("transfer_date",)
