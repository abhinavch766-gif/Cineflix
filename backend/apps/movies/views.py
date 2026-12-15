from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole
from .models import Genre, Movie
from .serializers import GenreSerializer, MovieDetailSerializer, MovieListSerializer
from .tmdb_service import TMDBClient, TMDBConfigurationError


class GenreListView(generics.ListCreateAPIView):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAdminRole()]


class MovieListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = MovieListSerializer
    search_fields = ["title", "tagline", "director", "synopsis"]
    ordering_fields = ["popularity_score", "rating_avg", "release_date", "title"]
    ordering = ["-popularity_score", "-release_date"]

    def get_queryset(self):
        qs = Movie.objects.prefetch_related("genres").all()
        params = self.request.query_params

        status_filter = params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)

        genre = params.get("genre")
        if genre:
            qs = qs.filter(Q(genres__slug=genre) | Q(genres__name__iexact=genre))

        language = params.get("language")
        if language:
            qs = qs.filter(language__iexact=language)

        city_id = params.get("city")
        if city_id:
            qs = qs.filter(
                shows__screen__theatre__city_id=city_id,
                shows__status="SCHEDULED",
                shows__start_time__gte=timezone.now(),
            )

        is_featured = params.get("is_featured")
        if is_featured in ("true", "1"):
            qs = qs.filter(is_featured=True)

        return qs.distinct()


class MovieDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = MovieDetailSerializer
    queryset = Movie.objects.prefetch_related("genres").all()

    def get_object(self):
        lookup = self.kwargs["lookup"]
        qs = self.get_queryset()
        if lookup.isdigit():
            return generics.get_object_or_404(qs, id=int(lookup))
        return generics.get_object_or_404(qs, slug=lookup)


class AdminMovieListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminRole]
    queryset = Movie.objects.prefetch_related("genres").all()
    serializer_class = MovieDetailSerializer
    search_fields = ["title", "director"]
    filterset_fields = ["status", "language", "is_featured"]

    def perform_create(self, serializer):
        movie = serializer.save()
        from apps.analytics.services import log_admin_action

        log_admin_action(
            actor=self.request.user,
            action="MOVIE_CREATED",
            entity_type="Movie",
            entity_id=str(movie.id),
            after_state={"title": movie.title, "status": movie.status},
            request=self.request,
        )


class AdminMovieDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    queryset = Movie.objects.prefetch_related("genres").all()
    serializer_class = MovieDetailSerializer

    def perform_update(self, serializer):
        before = {"title": serializer.instance.title, "status": serializer.instance.status}
        movie = serializer.save()
        from apps.analytics.services import log_admin_action

        log_admin_action(
            actor=self.request.user,
            action="MOVIE_UPDATED",
            entity_type="Movie",
            entity_id=str(movie.id),
            before_state=before,
            after_state={"title": movie.title, "status": movie.status},
            request=self.request,
        )

    def perform_destroy(self, instance):
        movie_id = str(instance.id)
        title = instance.title
        instance.delete()
        from apps.analytics.services import log_admin_action

        log_admin_action(
            actor=self.request.user,
            action="MOVIE_DELETED",
            entity_type="Movie",
            entity_id=movie_id,
            before_state={"title": title},
            request=self.request,
        )


class AdminTMDBSyncView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request):
        category = request.data.get("category", "now_playing")
        limit = min(int(request.data.get("limit", 10)), 20)
        client = TMDBClient()
        try:
            movies = client.sync_movies(category=category, limit=limit)
        except TMDBConfigurationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"detail": f"TMDB sync failed: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(
            {
                "synced_count": len(movies),
                "movies": MovieListSerializer(movies, many=True).data,
            }
        )
