from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Review(models.Model):
    APPROVED = "APPROVED"
    PENDING = "PENDING"
    HIDDEN = "HIDDEN"
    MODERATION_CHOICES = [
        (APPROVED, "Approved"),
        (PENDING, "Pending Review"),
        (HIDDEN, "Hidden"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews"
    )
    movie = models.ForeignKey(
        "movies.Movie", on_delete=models.CASCADE, related_name="reviews"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    title = models.CharField(max_length=150, blank=True)
    comment = models.TextField()
    is_verified_booking = models.BooleanField(default=False)
    moderation_status = models.CharField(
        max_length=16, choices=MODERATION_CHOICES, default=APPROVED, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "reviews"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "movie"], name="uq_user_movie_review"),
        ]

    def __str__(self):
        return f"Review<{self.user.email} -> {self.movie.title}: {self.rating}/10>"


class Watchlist(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="watchlists"
    )
    movie = models.ForeignKey(
        "movies.Movie", on_delete=models.CASCADE, related_name="watchlisted_by"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "watchlists"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "movie"], name="uq_user_movie_watchlist"),
        ]

    def __str__(self):
        return f"Watchlist<{self.user.email} -> {self.movie.title}>"
