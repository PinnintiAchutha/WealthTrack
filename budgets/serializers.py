"""DRF serializers for budgets and budget alerts."""

from rest_framework import serializers

from .models import Budget, BudgetAlert


class BudgetSerializer(serializers.ModelSerializer):
    """Serializer for Budget."""

    category_name = serializers.CharField(source="category.name", read_only=True, default="Overall")

    class Meta:
        model = Budget
        fields = [
            "id",
            "name",
            "category",
            "category_name",
            "period_type",
            "limit_amount",
            "alert_threshold_pct",
            "start_date",
            "end_date",
            "rollover_enabled",
            "is_active",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class BudgetAlertSerializer(serializers.ModelSerializer):
    """Serializer for BudgetAlert."""

    budget_name = serializers.CharField(source="budget.name", read_only=True)

    class Meta:
        model = BudgetAlert
        fields = [
            "id",
            "budget",
            "budget_name",
            "level",
            "utilization_pct",
            "spent_amount",
            "limit_amount",
            "message",
            "is_acknowledged",
            "created_at",
        ]
