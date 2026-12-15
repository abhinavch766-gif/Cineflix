from django.conf import settings
from django.db import models


class Booking(models.Model):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    FAILED = "FAILED"
    STATUS_CHOICES = [
        (PENDING, "Pending Payment"),
        (CONFIRMED, "Confirmed"),
        (CANCELLED, "Cancelled"),
        (EXPIRED, "Expired"),
        (FAILED, "Payment Failed"),
    ]

    booking_code = models.CharField(max_length=32, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings"
    )
    show = models.ForeignKey(
        "shows.Show", on_delete=models.PROTECT, related_name="bookings"
    )
    hold = models.ForeignKey(
        "seating.SeatHold",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings",
    )
    idempotency_key = models.CharField(max_length=128, unique=True, db_index=True)
    ticket_subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    food_subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    convenience_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=PENDING, db_index=True
    )
    qr_payload = models.TextField(blank=True)
    qr_signature = models.CharField(max_length=128, blank=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bookings"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status", "created_at"], name="idx_booking_user_st"),
            models.Index(fields=["show", "status"], name="idx_booking_show_st"),
        ]

    def __str__(self):
        return f"Booking<{self.booking_code}> ({self.status})"


class BookingSeat(models.Model):
    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (ACTIVE, "Active"),
        (CANCELLED, "Cancelled"),
    ]

    booking = models.ForeignKey(
        Booking, on_delete=models.CASCADE, related_name="booking_seats"
    )
    show_seat = models.ForeignKey(
        "shows.ShowSeat", on_delete=models.PROTECT, related_name="booking_seats"
    )
    show = models.ForeignKey(
        "shows.Show", on_delete=models.PROTECT, related_name="booking_seats"
    )
    seat = models.ForeignKey(
        "seating.Seat", on_delete=models.PROTECT, related_name="booking_seats"
    )
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=ACTIVE)
    # Database-enforced unique lock token ("show_id:seat_id") while ACTIVE, NULL when CANCELLED.
    active_lock_token = models.CharField(
        max_length=64, unique=True, null=True, blank=True
    )

    class Meta:
        db_table = "booking_seats"
        constraints = [
            models.UniqueConstraint(
                fields=["booking", "show_seat"], name="uq_booking_show_seat"
            ),
        ]

    def __str__(self):
        return f"{self.booking.booking_code} - {self.seat.row_label}{self.seat.seat_number} ({self.status})"
