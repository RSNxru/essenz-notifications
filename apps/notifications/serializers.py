from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "channel",
            "recipient",
            "subject",
            "body",
            "metadata",
            "status",
            "attempts",
            "error_message",
            "created_at",
            "sent_at",
        ]
        read_only_fields = ["status", "attempts", "error_message", "created_at", "sent_at"]
