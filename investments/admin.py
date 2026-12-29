"""Django admin registration for investments."""

from django.contrib import admin

from .models import Investment, InvestmentTransaction, PortfolioValuationSnapshot


@admin.register(Investment)
class InvestmentAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "asset_class", "quantity", "average_buy_price", "current_manual_price")
    list_filter = ("asset_class",)


@admin.register(InvestmentTransaction)
class InvestmentTransactionAdmin(admin.ModelAdmin):
    list_display = ("investment", "action_type", "quantity", "price_per_unit", "transaction_date")


@admin.register(PortfolioValuationSnapshot)
class PortfolioValuationSnapshotAdmin(admin.ModelAdmin):
    list_display = ("user", "snapshot_date", "total_cost_basis", "total_value")
