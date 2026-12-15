from django.conf import settings
from django.db import models


class Notification(models.Model):
    IN_APP = "IN_APP"
    EMAIL = "EMAIL"
    SMS = "SMS"
    CHANNEL_CHOICES = [
        (IN_APP, "In-App"),
        (EMAIL, "Email"),
        (SMS, "Simulated SMS"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    channel = models.CharField(max_length=16, choices=CHANNEL_CHOICES, default=IN_APP)
    title = models.CharField(max_length=200)
    message = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read", "created_at"], name="idx_notif_user_read"),
        ]

    def __str__(self):
        return f"[{self.channel}] {self.user.email}: {self.title}"


class NotificationLog(models.Model):
    SENT = "SENT"
    FAILED = "FAILED"
    SIMULATED = "SIMULATED"
    STATUS_CHOICES = [
        (SENT, "Sent"),
        (FAILED, "Failed"),
        (SIMULATED, "Simulated Delivery"),
    ]

    notification = models.ForeignKey(
        Notification, on_delete=models.CASCADE, related_name="logs"
    )
    recipient = models.CharField(max_length=255)
    channel = models.CharField(max_length=16)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=SIMULATED)
    provider_response = models.CharField(max_length=255, blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notification_logs"
        ordering = ["-sent_at"]
