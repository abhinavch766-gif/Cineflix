from django.conf import settings
from django.db import models


class Show(models.Model):
    SCHEDULED = "SCHEDULED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    STATUS_CHOICES = [
        (SCHEDULED, "Scheduled"),
        (CANCELLED, "Cancelled"),
        (COMPLETED, "Completed"),
    ]

    movie = models.ForeignKey(
        "movies.Movie", on_delete=models.PROTECT, related_name="shows"
    )
    screen = models.ForeignKey(
        "theatres.Screen", on_delete=models.PROTECT, related_name="shows"
    )
    start_time = models.DateTimeField(db_index=True)
    end_time = models.DateTimeField()
    base_price = models.DecimalField(max_digits=8, decimal_places=2, default=220.00)
    language = models.CharField(max_length=50, default="English")
    format = models.CharField(max_length=16, default="2D")
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=SCHEDULED, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "shows"
        ordering = ["start_time"]
        indexes = [
            models.Index(fields=["movie", "start_time", "status"], name="idx_show_movie_time"),
            models.Index(fields=["screen", "start_time"], name="idx_show_screen_time"),
        ]

    def __str__(self):
        return f"{self.movie.title} @ {self.screen.theatre.name} ({self.start_time})"


class ShowSeat(models.Model):
    AVAILABLE = "AVAILABLE"
    HELD = "HELD"
    BOOKED = "BOOKED"
    BLOCKED = "BLOCKED"
    STATUS_CHOICES = [
        (AVAILABLE, "Available"),
        (HELD, "Temporarily Held"),
        (BOOKED, "Booked"),
        (BLOCKED, "Blocked"),
    ]

    show = models.ForeignKey(
        Show, on_delete=models.CASCADE, related_name="show_seats"
    )
    seat = models.ForeignKey(
        "seating.Seat", on_delete=models.PROTECT, related_name="show_seats"
    )
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=AVAILABLE, db_index=True
    )
    locked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="locked_show_seats",
    )
    hold_expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    final_price = models.DecimalField(max_digits=8, decimal_places=2, default=220.00)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "show_seats"
        ordering = ["seat__grid_row", "seat__grid_col"]
        constraints = [
            models.UniqueConstraint(fields=["show", "seat"], name="uq_show_seat"),
        ]
        indexes = [
            models.Index(
                fields=["show", "status", "hold_expires_at"],
                name="idx_showseat_status_exp",
            ),
        ]

    def __str__(self):
        return f"Show#{self.show_id} Seat {self.seat.row_label}{self.seat.seat_number} ({self.status})"
