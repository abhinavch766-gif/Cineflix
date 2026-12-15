from django.db import models
from django.utils.text import slugify


class Genre(models.Model):
    tmdb_id = models.PositiveIntegerField(unique=True, null=True, blank=True)
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        db_table = "genres"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Movie(models.Model):
    NOW_SHOWING = "NOW_SHOWING"
    UPCOMING = "UPCOMING"
    ARCHIVED = "ARCHIVED"
    STATUS_CHOICES = [
        (NOW_SHOWING, "Now Showing"),
        (UPCOMING, "Upcoming"),
        (ARCHIVED, "Archived"),
    ]

    tmdb_id = models.PositiveIntegerField(unique=True, null=True, blank=True, db_index=True)
    title = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    tagline = models.CharField(max_length=255, blank=True)
    synopsis = models.TextField()
    runtime_mins = models.PositiveSmallIntegerField(default=130)
    release_date = models.DateField(db_index=True)
    language = models.CharField(max_length=50, default="English", db_index=True)
    certification = models.CharField(max_length=16, default="UA")
    director = models.CharField(max_length=150, blank=True)
    cast_list = models.JSONField(default=list, blank=True)
    poster_url = models.URLField(max_length=600, blank=True)
    backdrop_url = models.URLField(max_length=600, blank=True)
    trailer_url = models.URLField(max_length=600, blank=True)
    rating_avg = models.DecimalField(max_digits=3, decimal_places=1, default=0.0)
    rating_count = models.PositiveIntegerField(default=0)
    popularity_score = models.FloatField(default=0.0, db_index=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=NOW_SHOWING, db_index=True
    )
    is_featured = models.BooleanField(default=False, db_index=True)
    genres = models.ManyToManyField(Genre, through="MovieGenre", related_name="movies")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "movies"
        ordering = ["-popularity_score", "-release_date"]
        indexes = [
            models.Index(fields=["status", "popularity_score"], name="idx_movie_status_pop"),
            models.Index(fields=["status", "release_date"], name="idx_movie_status_rel"),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:240] or "movie"
            candidate = base
            counter = 1
            while Movie.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base}-{counter}"
                counter += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class MovieGenre(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="movie_genres")
    genre = models.ForeignKey(Genre, on_delete=models.CASCADE, related_name="movie_genres")

    class Meta:
        db_table = "movie_genres"
        constraints = [
            models.UniqueConstraint(fields=["movie", "genre"], name="uq_movie_genre"),
        ]

    def __str__(self):
        return f"{self.movie.title} - {self.genre.name}"
