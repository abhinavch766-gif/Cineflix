from rest_framework import serializers

from .models import Genre, Movie, MovieGenre


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ["id", "tmdb_id", "name", "slug"]


class MovieListSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)

    class Meta:
        model = Movie
        fields = [
            "id",
            "tmdb_id",
            "title",
            "slug",
            "tagline",
            "runtime_mins",
            "release_date",
            "language",
            "certification",
            "poster_url",
            "backdrop_url",
            "rating_avg",
            "rating_count",
            "popularity_score",
            "status",
            "is_featured",
            "genres",
        ]


class MovieDetailSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    genre_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False
    )

    class Meta:
        model = Movie
        fields = [
            "id",
            "tmdb_id",
            "title",
            "slug",
            "tagline",
            "synopsis",
            "runtime_mins",
            "release_date",
            "language",
            "certification",
            "director",
            "cast_list",
            "poster_url",
            "backdrop_url",
            "trailer_url",
            "rating_avg",
            "rating_count",
            "popularity_score",
            "status",
            "is_featured",
            "genres",
            "genre_ids",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]

    def create(self, validated_data):
        genre_ids = validated_data.pop("genre_ids", [])
        movie = super().create(validated_data)
        for gid in genre_ids:
            if Genre.objects.filter(id=gid).exists():
                MovieGenre.objects.get_or_create(movie=movie, genre_id=gid)
        return movie

    def update(self, instance, validated_data):
        genre_ids = validated_data.pop("genre_ids", None)
        movie = super().update(instance, validated_data)
        if genre_ids is not None:
            MovieGenre.objects.filter(movie=movie).delete()
            for gid in genre_ids:
                if Genre.objects.filter(id=gid).exists():
                    MovieGenre.objects.get_or_create(movie=movie, genre_id=gid)
        return movie
