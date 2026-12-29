"""DRF serializers for loans and loan payments."""

from rest_framework import serializers

from .models import Loan, LoanPayment


class LoanPaymentSerializer(serializers.ModelSerializer):
    """Serializer for LoanPayment."""

    class Meta:
        model = LoanPayment
        fields = [
            "id",
            "loan",
            "payment_date",
            "amount_paid",
            "principal_component",
            "interest_component",
            "remaining_balance",
            "notes",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "principal_component",
            "interest_component",
            "remaining_balance",
            "created_at",
        ]


class LoanSerializer(serializers.ModelSerializer):
    """Serializer for Loan."""

    paid_principal = serializers.ReadOnlyField()
    repayment_progress_pct = serializers.ReadOnlyField()

    class Meta:
        model = Loan
        fields = [
            "id",
            "name",
            "lender",
            "loan_type",
            "principal_amount",
            "outstanding_balance",
            "annual_interest_rate",
            "tenure_months",
            "emi_amount",
            "start_date",
            "next_due_date",
            "status",
            "notes",
            "paid_principal",
            "repayment_progress_pct",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "emi_amount", "status", "created_at", "updated_at"]
