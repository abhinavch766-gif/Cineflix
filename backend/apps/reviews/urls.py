from django.urls import path

from .views import (
    AdminReviewListView,
    AdminReviewModerationView,
    MovieReviewListCreateView,
    WatchlistListToggleView,
)

urlpatterns = [
    path("movies/<int:movie_id>/", MovieReviewListCreateView.as_view(), name="movie-reviews"),
    path("watchlist/", WatchlistListToggleView.as_view(), name="watchlist"),
    path("admin/", AdminReviewListView.as_view(), name="admin-review-list"),
    path("admin/<int:pk>/moderate/", AdminReviewModerationView.as_view(), name="admin-review-moderate"),
]
