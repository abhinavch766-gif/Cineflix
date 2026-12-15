from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.movies.serializers import MovieListSerializer
from .services import HybridRecommendationEngine


class PersonalizedRecommendationsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        city_id = request.query_params.get("city")
        city_int = int(city_id) if city_id and city_id.isdigit() else None
        if not city_int and request.user.is_authenticated and hasattr(request.user, "profile"):
            city_int = request.user.profile.preferred_city_id

        limit = min(int(request.query_params.get("limit", 10)), 24)
        ranked = HybridRecommendationEngine.recommend_for_user(
            user=request.user, city_id=city_int, limit=limit
        )
        return Response(
            [
                {
                    "movie": MovieListSerializer(item["movie"]).data,
                    "score": item["score"],
                    "breakdown": item["breakdown"],
                    "reason_tags": item["reason_tags"],
                }
                for item in ranked
            ]
        )


class SimilarMoviesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, movie_id):
        limit = min(int(request.query_params.get("limit", 6)), 12)
        ranked = HybridRecommendationEngine.similar_movies(movie_id=movie_id, limit=limit)
        return Response(
            [
                {
                    "movie": MovieListSerializer(item["movie"]).data,
                    "score": item["score"],
                }
                for item in ranked
            ]
        )
