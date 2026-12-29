"""DRF serializers for notifications."""

from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for Notification."""

    class Meta:
        model = Notification
        fields = [
            "id",
            "category",
            "priority",
            "title",
            "message",
            "action_url",
            "is_read",
            "read_at",
            "created_at",
        ]
        read_only_fields = ["id", "read_at", "created_at"]
