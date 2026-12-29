"""Django admin registration for budgets."""

from django.contrib import admin

from .models import Budget, BudgetAlert


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "period_type", "limit_amount", "is_active")
    list_filter = ("period_type", "is_active")


@admin.register(BudgetAlert)
class BudgetAlertAdmin(admin.ModelAdmin):
    list_display = ("budget", "level", "utilization_pct", "is_acknowledged", "created_at")
    list_filter = ("level", "is_acknowledged")
