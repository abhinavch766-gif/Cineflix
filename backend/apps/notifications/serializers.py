from rest_framework import serializers

from .models import Notification, NotificationLog


class NotificationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationLog
        fields = ["id", "recipient", "channel", "status", "provider_response", "sent_at"]


class NotificationSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    logs = NotificationLogSerializer(many=True, read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id",
            "user",
            "user_email",
            "channel",
            "title",
            "message",
            "metadata",
            "is_read",
            "logs",
            "created_at",
        ]
