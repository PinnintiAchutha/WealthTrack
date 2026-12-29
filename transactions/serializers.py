"""DRF serializers for transactions, categories, and tags."""

from rest_framework import serializers

from .models import ExpenseCategory, IncomeCategory, Transaction, TransactionTag


class IncomeCategorySerializer(serializers.ModelSerializer):
    """Serializer for IncomeCategory."""

    class Meta:
        model = IncomeCategory
        fields = ["id", "name", "income_type", "icon", "color", "is_system"]
        read_only_fields = ["id", "is_system"]


class ExpenseCategorySerializer(serializers.ModelSerializer):
    """Serializer for ExpenseCategory."""

    class Meta:
        model = ExpenseCategory
        fields = ["id", "name", "icon", "color", "is_essential", "is_system"]
        read_only_fields = ["id", "is_system"]


class TransactionTagSerializer(serializers.ModelSerializer):
    """Serializer for TransactionTag."""

    class Meta:
        model = TransactionTag
        fields = ["id", "name", "color"]
        read_only_fields = ["id"]


class TransactionSerializer(serializers.ModelSerializer):
    """Serializer for unified Transaction records."""

    account_name = serializers.CharField(source="account.name", read_only=True)
    category_name = serializers.ReadOnlyField()

    class Meta:
        model = Transaction
        fields = [
            "id",
            "account",
            "account_name",
            "transaction_type",
            "amount",
            "transaction_date",
            "title",
            "description",
            "income_category",
            "expense_category",
            "category_name",
            "payment_method",
            "merchant",
            "source_name",
            "reference_number",
            "tags",
            "is_recurring_instance",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
