"""DRF serializers for authentication, profile, and preferences."""

from rest_framework import serializers

from .models import User, UserPreference, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for UserProfile."""

    display_name = serializers.ReadOnlyField()
    initials = serializers.ReadOnlyField()

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "full_name",
            "display_name",
            "initials",
            "phone_number",
            "date_of_birth",
            "occupation",
            "monthly_income_target",
            "country",
            "city",
            "bio",
            "risk_tolerance",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]


class UserPreferenceSerializer(serializers.ModelSerializer):
    """Serializer for UserPreference."""

    class Meta:
        model = UserPreference
        fields = [
            "id",
            "theme",
            "default_currency",
            "date_format",
            "fiscal_month_start_day",
            "budget_alert_threshold_pct",
            "in_app_notifications",
            "compact_tables",
            "show_forecast_estimates",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]


class UserSerializer(serializers.ModelSerializer):
    """Serializer for authenticated User."""

    profile = UserProfileSerializer(read_only=True)
    preferences = UserPreferenceSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "role",
            "is_active",
            "is_verified",
            "date_joined",
            "profile",
            "preferences",
        ]
        read_only_fields = ["id", "role", "is_active", "is_verified", "date_joined"]


class RegisterSerializer(serializers.Serializer):
    """Serializer for API user registration."""

    email = serializers.EmailField()
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)
    full_name = serializers.CharField(max_length=200, required=False, default="")
    default_currency = serializers.CharField(max_length=10, required=False, default="USD")


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for API password change."""

    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)


class LocalPasswordResetRequestSerializer(serializers.Serializer):
    """Serializer for requesting a local password reset token."""

    email = serializers.EmailField()


class LocalPasswordResetConfirmSerializer(serializers.Serializer):
    """Serializer for confirming a local password reset."""

    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=8)
