from django.urls import path

from .views import (
    AdminMovieDetailView,
    AdminMovieListCreateView,
    AdminTMDBSyncView,
    GenreListView,
    MovieDetailView,
    MovieListView,
)

urlpatterns = [
    path("", MovieListView.as_view(), name="movie-list"),
    path("genres/", GenreListView.as_view(), name="genre-list"),
    path("admin/", AdminMovieListCreateView.as_view(), name="admin-movie-list"),
    path("admin/tmdb-sync/", AdminTMDBSyncView.as_view(), name="admin-tmdb-sync"),
    path("admin/<int:pk>/", AdminMovieDetailView.as_view(), name="admin-movie-detail"),
    path("<str:lookup>/", MovieDetailView.as_view(), name="movie-detail"),
]
