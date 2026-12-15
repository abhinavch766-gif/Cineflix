import uuid

from django.conf import settings
from django.db import models


class SeatCategory(models.Model):
    STANDARD = "STANDARD"
    PREMIUM = "PREMIUM"
    RECLINER = "RECLINER"
    CATEGORY_CHOICES = [
        (STANDARD, "Standard"),
        (PREMIUM, "Premium"),
        (RECLINER, "Recliner"),
    ]

    name = models.CharField(max_length=32, unique=True, choices=CATEGORY_CHOICES)
    display_name = models.CharField(max_length=64)
    base_multiplier = models.DecimalField(max_digits=4, decimal_places=2, default=1.00)
    color_hex = models.CharField(max_length=16, default="#10B981")
    display_order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = "seat_categories"
        verbose_name_plural = "Seat Categories"
        ordering = ["display_order"]

    def __str__(self):
        return self.display_name


class Seat(models.Model):
    screen = models.ForeignKey(
        "theatres.Screen", on_delete=models.CASCADE, related_name="seats"
    )
    category = models.ForeignKey(
        SeatCategory, on_delete=models.PROTECT, related_name="seats"
    )
    row_label = models.CharField(max_length=8)
    seat_number = models.PositiveSmallIntegerField()
    grid_row = models.PositiveSmallIntegerField()
    grid_col = models.PositiveSmallIntegerField()
    is_aisle_gap = models.BooleanField(default=False)
    is_accessible = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "seats"
        ordering = ["grid_row", "grid_col"]
        constraints = [
            models.UniqueConstraint(
                fields=["screen", "row_label", "seat_number"],
                name="uq_screen_row_seat_num",
            ),
            models.UniqueConstraint(
                fields=["screen", "grid_row", "grid_col"],
                name="uq_screen_grid_pos",
            ),
        ]

    def __str__(self):
        return f"{self.screen.name} {self.row_label}{self.seat_number}"


class SeatHold(models.Model):
    ACTIVE = "ACTIVE"
    CONVERTED = "CONVERTED"
    EXPIRED = "EXPIRED"
    RELEASED = "RELEASED"
    STATUS_CHOICES = [
        (ACTIVE, "Active"),
        (CONVERTED, "Converted to Booking"),
        (EXPIRED, "Expired"),
        (RELEASED, "Released"),
    ]

    hold_token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    show = models.ForeignKey(
        "shows.Show", on_delete=models.CASCADE, related_name="seat_holds"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="seat_holds"
    )
    seat_ids = models.JSONField(default=list)
    expires_at = models.DateTimeField(db_index=True)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=ACTIVE, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "seat_holds"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["show", "status", "expires_at"], name="idx_hold_show_status_exp"),
            models.Index(fields=["user", "status"], name="idx_hold_user_status"),
        ]

    def __str__(self):
        return f"Hold<{self.hold_token}> ({self.status})"
