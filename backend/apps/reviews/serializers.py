from django.db.models import Avg, Count
from rest_framework import serializers

from apps.movies.serializers import MovieListSerializer
from .models import Review, Watchlist


def recalculate_movie_rating(movie):
    agg = Review.objects.filter(
        movie=movie, moderation_status=Review.APPROVED
    ).aggregate(avg=Avg("rating"), cnt=Count("id"))
    if agg["cnt"] and agg["avg"] is not None:
        movie.rating_avg = round(float(agg["avg"]), 1)
        movie.rating_count = agg["cnt"]
        movie.save(update_fields=["rating_avg", "rating_count"])


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.full_name", read_only=True)
    movie_title = serializers.CharField(source="movie.title", read_only=True)

    class Meta:
        model = Review
        fields = [
            "id",
            "user",
            "user_name",
            "movie",
            "movie_title",
            "rating",
            "title",
            "comment",
            "is_verified_booking",
            "moderation_status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "is_verified_booking",
            "moderation_status",
            "created_at",
            "updated_at",
        ]


class AdminReviewModerationSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.full_name", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)
    movie_title = serializers.CharField(source="movie.title", read_only=True)

    class Meta:
        model = Review
        fields = [
            "id",
            "user_name",
            "user_email",
            "movie",
            "movie_title",
            "rating",
            "title",
            "comment",
            "is_verified_booking",
            "moderation_status",
            "created_at",
        ]


class WatchlistSerializer(serializers.ModelSerializer):
    movie_detail = MovieListSerializer(source="movie", read_only=True)

    class Meta:
        model = Watchlist
        fields = ["id", "movie", "movie_detail", "created_at"]
        read_only_fields = ["id", "created_at"]
