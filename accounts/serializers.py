"""DRF serializers for accounts and transfers."""

from rest_framework import serializers

from .models import Account, AccountBalanceSnapshot, AccountTransfer


class AccountSerializer(serializers.ModelSerializer):
    """Serializer for Account model."""

    available_credit = serializers.ReadOnlyField()
    is_liability = serializers.ReadOnlyField()
    account_type_display = serializers.CharField(source="get_account_type_display", read_only=True)

    class Meta:
        model = Account
        fields = [
            "id",
            "name",
            "institution",
            "account_number_last4",
            "account_type",
            "account_type_display",
            "currency",
            "balance",
            "credit_limit",
            "interest_rate",
            "is_active",
            "include_in_net_worth",
            "color",
            "notes",
            "is_liability",
            "available_credit",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class AccountBalanceSnapshotSerializer(serializers.ModelSerializer):
    """Serializer for AccountBalanceSnapshot."""

    class Meta:
        model = AccountBalanceSnapshot
        fields = ["id", "account", "snapshot_date", "balance"]


class AccountTransferSerializer(serializers.ModelSerializer):
    """Serializer for AccountTransfer."""

    from_account_name = serializers.CharField(source="from_account.name", read_only=True)
    to_account_name = serializers.CharField(source="to_account.name", read_only=True)

    class Meta:
        model = AccountTransfer
        fields = [
            "id",
            "from_account",
            "from_account_name",
            "to_account",
            "to_account_name",
            "amount",
            "transfer_date",
            "reference",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
