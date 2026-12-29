"""DRF serializers for audit logs."""

from rest_framework import serializers

from .models import AuditLog, UserActivityLog


class AuditLogSerializer(serializers.ModelSerializer):
    """Serializer for AuditLog."""

    username = serializers.CharField(source="user.username", read_only=True, default="system")

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "username",
            "action",
            "severity",
            "entity_type",
            "entity_id",
            "description",
            "old_values",
            "new_values",
            "ip_address",
            "created_at",
        ]


class UserActivityLogSerializer(serializers.ModelSerializer):
    """Serializer for UserActivityLog."""

    class Meta:
        model = UserActivityLog
        fields = ["id", "path", "method", "status_code", "duration_ms", "ip_address", "created_at"]
