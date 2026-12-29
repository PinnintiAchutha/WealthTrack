"""DRF serializers for recurring transactions."""

from rest_framework import serializers

from .models import RecurringTransaction


class RecurringTransactionSerializer(serializers.ModelSerializer):
    """Serializer for RecurringTransaction."""

    account_name = serializers.CharField(source="account.name", read_only=True)

    class Meta:
        model = RecurringTransaction
        fields = [
            "id",
            "title",
            "account",
            "account_name",
            "transaction_type",
            "amount",
            "frequency",
            "income_category",
            "expense_category",
            "merchant_or_source",
            "start_date",
            "next_run_date",
            "last_run_date",
            "end_date",
            "is_subscription",
            "auto_execute",
            "is_active",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "last_run_date", "created_at", "updated_at"]
