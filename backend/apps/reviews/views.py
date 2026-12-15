from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole
from apps.bookings.models import Booking
from apps.movies.models import Movie
from .models import Review, Watchlist
from .serializers import (
    AdminReviewModerationSerializer,
    ReviewSerializer,
    WatchlistSerializer,
    recalculate_movie_rating,
)


class MovieReviewListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request, movie_id):
        reviews = (
            Review.objects.select_related("user", "movie")
            .filter(movie_id=movie_id, moderation_status=Review.APPROVED)
            .order_by("-is_verified_booking", "-created_at")
        )
        return Response(ReviewSerializer(reviews, many=True).data)

    def post(self, request, movie_id):
        movie = get_object_or_404(Movie, id=movie_id)
        serializer = ReviewSerializer(data={**request.data, "movie": movie.id})
        serializer.is_valid(raise_exception=True)

        has_booking = Booking.objects.filter(
            user=request.user,
            show__movie=movie,
            status=Booking.CONFIRMED,
        ).exists()

        review, created = Review.objects.update_or_create(
            user=request.user,
            movie=movie,
            defaults={
                "rating": serializer.validated_data["rating"],
                "title": serializer.validated_data.get("title", ""),
                "comment": serializer.validated_data["comment"],
                "is_verified_booking": has_booking,
            },
        )
        recalculate_movie_rating(movie)
        return Response(
            ReviewSerializer(review).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class WatchlistListToggleView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        items = (
            Watchlist.objects.select_related("movie")
            .prefetch_related("movie__genres")
            .filter(user=request.user)
        )
        return Response(WatchlistSerializer(items, many=True).data)

    def post(self, request):
        movie_id = request.data.get("movie_id")
        movie = get_object_or_404(Movie, id=movie_id)
        existing = Watchlist.objects.filter(user=request.user, movie=movie).first()
        if existing:
            existing.delete()
            return Response({"saved": False, "movie_id": movie.id})
        Watchlist.objects.create(user=request.user, movie=movie)
        return Response({"saved": True, "movie_id": movie.id}, status=status.HTTP_201_CREATED)


class AdminReviewListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AdminReviewModerationSerializer
    queryset = Review.objects.select_related("user", "movie").all()
    filterset_fields = ["moderation_status", "movie", "is_verified_booking"]
    search_fields = ["comment", "title", "user__email", "movie__title"]


class AdminReviewModerationView(APIView):
    permission_classes = [IsAdminRole]

    def patch(self, request, pk):
        review = get_object_or_404(Review.objects.select_related("movie"), id=pk)
        new_status = request.data.get("moderation_status")
        if new_status not in dict(Review.MODERATION_CHOICES):
            return Response({"detail": "Invalid moderation_status."}, status=status.HTTP_400_BAD_REQUEST)
        before = review.moderation_status
        review.moderation_status = new_status
        review.save(update_fields=["moderation_status", "updated_at"])
        recalculate_movie_rating(review.movie)

        from apps.analytics.services import log_admin_action

        log_admin_action(
            actor=request.user,
            action="REVIEW_MODERATED",
            entity_type="Review",
            entity_id=str(review.id),
            before_state={"moderation_status": before},
            after_state={"moderation_status": new_status},
            request=request,
        )
        return Response(AdminReviewModerationSerializer(review).data)
