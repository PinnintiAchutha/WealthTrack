"""Django admin registration for savings."""

from django.contrib import admin

from .models import SavingsContribution, SavingsGoal


@admin.register(SavingsGoal)
class SavingsGoalAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "goal_type", "target_amount", "current_amount", "status")
    list_filter = ("goal_type", "status")


@admin.register(SavingsContribution)
class SavingsContributionAdmin(admin.ModelAdmin):
    list_display = ("goal", "user", "amount", "contribution_date")
