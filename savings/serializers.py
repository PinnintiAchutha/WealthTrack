"""DRF serializers for savings goals and contributions."""

from rest_framework import serializers

from .models import SavingsContribution, SavingsGoal


class SavingsContributionSerializer(serializers.ModelSerializer):
    """Serializer for SavingsContribution."""

    class Meta:
        model = SavingsContribution
        fields = ["id", "goal", "amount", "contribution_date", "notes", "created_at"]
        read_only_fields = ["id", "created_at"]


class SavingsGoalSerializer(serializers.ModelSerializer):
    """Serializer for SavingsGoal."""

    progress_pct = serializers.ReadOnlyField()
    remaining_amount = serializers.ReadOnlyField()

    class Meta:
        model = SavingsGoal
        fields = [
            "id",
            "name",
            "goal_type",
            "linked_account",
            "target_amount",
            "current_amount",
            "monthly_contribution_target",
            "target_date",
            "status",
            "priority",
            "notes",
            "progress_pct",
            "remaining_amount",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
