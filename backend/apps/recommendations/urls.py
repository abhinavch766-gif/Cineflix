from django.urls import path

from .views import PersonalizedRecommendationsView, SimilarMoviesView

urlpatterns = [
    path("", PersonalizedRecommendationsView.as_view(), name="recommendations-for-me"),
    path("similar/<int:movie_id>/", SimilarMoviesView.as_view(), name="recommendations-similar"),
]
