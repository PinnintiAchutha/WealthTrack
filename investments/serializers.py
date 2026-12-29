"""DRF serializers for investments and transactions."""

from rest_framework import serializers

from .models import Investment, InvestmentTransaction


class InvestmentSerializer(serializers.ModelSerializer):
    """Serializer for Investment."""

    cost_basis = serializers.ReadOnlyField()
    current_value = serializers.ReadOnlyField()
    unrealized_pnl = serializers.ReadOnlyField()
    return_pct = serializers.ReadOnlyField()

    class Meta:
        model = Investment
        fields = [
            "id",
            "name",
            "symbol_or_code",
            "asset_class",
            "quantity",
            "average_buy_price",
            "current_manual_price",
            "interest_rate",
            "maturity_date",
            "last_valuation_date",
            "notes",
            "cost_basis",
            "current_value",
            "unrealized_pnl",
            "return_pct",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "last_valuation_date", "created_at", "updated_at"]


class InvestmentTransactionSerializer(serializers.ModelSerializer):
    """Serializer for InvestmentTransaction."""

    total_amount = serializers.ReadOnlyField()

    class Meta:
        model = InvestmentTransaction
        fields = [
            "id",
            "investment",
            "action_type",
            "quantity",
            "price_per_unit",
            "fees",
            "total_amount",
            "transaction_date",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
