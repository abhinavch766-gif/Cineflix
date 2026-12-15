from collections import defaultdict
from datetime import timedelta
from typing import Any, Dict, List

from django.db.models import Count
from django.utils import timezone

from apps.bookings.models import Booking
from apps.movies.models import Movie
from apps.reviews.models import Review, Watchlist


class HybridRecommendationEngine:
    """
    Transparent Weighted Hybrid Movie Recommendation Engine.
    Combines:
      1. Content-based genre cosine/weighted overlap from user's bookings, watchlist & reviews
      2. Movie Bayesian/normalized ratings
      3. Popularity (TMDB popularity + recent 14-day CINEFLIX booking velocity)
      4. Language & preferred-city availability affinity
    Gracefully falls back to popularity + rating ranking for cold-start/anonymous users.
    """

    @classmethod
    def recommend_for_user(
        cls, user=None, city_id: int = None, limit: int = 10
    ) -> List[Dict[str, Any]]:
        candidates = list(
            Movie.objects.prefetch_related("genres")
            .filter(status__in=[Movie.NOW_SHOWING, Movie.UPCOMING])
        )
        if not candidates:
            return []

        # Recent 14-day booking counts per movie across CINEFLIX
        cutoff = timezone.now() - timedelta(days=14)
        recent_counts = dict(
            Booking.objects.filter(status=Booking.CONFIRMED, created_at__gte=cutoff)
            .values("show__movie_id")
            .annotate(cnt=Count("id"))
            .values_list("show__movie_id", "cnt")
        )

        # Movies currently playing in user's selected/preferred city
        active_city_movies = set()
        if city_id:
            active_city_movies = set(
                Movie.objects.filter(
                    shows__screen__theatre__city_id=city_id,
                    shows__status="SCHEDULED",
                    shows__start_time__gte=timezone.now(),
                ).values_list("id", flat=True)
            )

        genre_weights: Dict[int, float] = defaultdict(float)
        language_weights: Dict[str, float] = defaultdict(float)
        booked_movie_ids = set()

        if user and getattr(user, "is_authenticated", False):
            # Bookings carry strong positive signal (3.0)
            for b in (
                Booking.objects.select_related("show__movie")
                .prefetch_related("show__movie__genres")
                .filter(user=user, status=Booking.CONFIRMED)
            ):
                booked_movie_ids.add(b.show.movie_id)
                language_weights[b.show.movie.language] += 2.0
                for g in b.show.movie.genres.all():
                    genre_weights[g.id] += 3.0

            # Watchlist carries medium signal (2.0)
            for w in (
                Watchlist.objects.select_related("movie")
                .prefetch_related("movie__genres")
                .filter(user=user)
            ):
                language_weights[w.movie.language] += 1.0
                for g in w.movie.genres.all():
                    genre_weights[g.id] += 2.0

            # Positive reviews (>= 7/10) carry strong signal (2.5), negative (<5) dampen
            for r in (
                Review.objects.select_related("movie")
                .prefetch_related("movie__genres")
                .filter(user=user)
            ):
                delta = 2.5 if r.rating >= 7 else (-1.0 if r.rating < 5 else 0.5)
                for g in r.movie.genres.all():
                    genre_weights[g.id] = max(0.0, genre_weights[g.id] + delta)

        has_history = sum(genre_weights.values()) > 0
        max_genre_weight = max(genre_weights.values()) if has_history else 1.0
        max_pop = max((m.popularity_score for m in candidates), default=1.0) or 1.0
        max_recent = max(recent_counts.values(), default=1) or 1

        scored: List[Dict[str, Any]] = []
        for movie in candidates:
            movie_genres = list(movie.genres.all())
            rating_norm = min(float(movie.rating_avg) / 10.0, 1.0)
            pop_norm = min(
                0.6 * (movie.popularity_score / max_pop)
                + 0.4 * (recent_counts.get(movie.id, 0) / max_recent),
                1.0,
            )

            reasons: List[str] = []
            if has_history and movie_genres:
                matched_genres = [g for g in movie_genres if genre_weights.get(g.id, 0) > 0]
                genre_score = sum(
                    genre_weights.get(g.id, 0) / max_genre_weight for g in movie_genres
                ) / len(movie_genres)
                genre_score = min(genre_score, 1.0)
                if matched_genres:
                    top_g = max(matched_genres, key=lambda g: genre_weights[g.id])
                    reasons.append(f"Matches your {top_g.name} taste")
            else:
                genre_score = 0.0

            lang_affinity = (
                1.0
                if language_weights.get(movie.language, 0) > 0
                else (0.3 if movie.status == Movie.NOW_SHOWING else 0.1)
            )
            city_affinity = 1.0 if (city_id and movie.id in active_city_movies) else 0.3
            affinity_score = 0.6 * lang_affinity + 0.4 * city_affinity

            if has_history:
                total_score = (
                    0.40 * genre_score
                    + 0.25 * rating_norm
                    + 0.20 * pop_norm
                    + 0.15 * affinity_score
                )
            else:
                total_score = 0.45 * rating_norm + 0.55 * pop_norm
                if movie.rating_avg >= 8:
                    reasons.append(f"Critically acclaimed ({movie.rating_avg}/10)")
                if recent_counts.get(movie.id, 0) > 0 or movie.popularity_score >= max_pop * 0.65:
                    reasons.append("Trending on CINEFLIX")

            if city_id and movie.id in active_city_movies:
                reasons.append("Showing in your city")
            if movie.id in booked_movie_ids:
                # Slightly demote already-booked movies so users discover fresh titles first
                total_score *= 0.85

            if not reasons:
                reasons.append("Popular pick")

            scored.append(
                {
                    "movie": movie,
                    "score": round(total_score, 4),
                    "breakdown": {
                        "genre_similarity": round(genre_score, 3),
                        "rating_score": round(rating_norm, 3),
                        "popularity_score": round(pop_norm, 3),
                        "affinity_score": round(affinity_score, 3),
                    },
                    "reason_tags": reasons[:3],
                }
            )

        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:limit]

    @classmethod
    def similar_movies(cls, movie_id: int, limit: int = 6) -> List[Dict[str, Any]]:
        target = Movie.objects.prefetch_related("genres").filter(id=movie_id).first()
        if not target:
            return []
        target_genres = {g.id for g in target.genres.all()}
        others = (
            Movie.objects.prefetch_related("genres")
            .exclude(id=target.id)
            .filter(status__in=[Movie.NOW_SHOWING, Movie.UPCOMING])
        )
        results = []
        for m in others:
            m_genres = {g.id for g in m.genres.all()}
            union = target_genres | m_genres
            jaccard = (len(target_genres & m_genres) / len(union)) if union else 0.0
            lang_bonus = 0.15 if m.language == target.language else 0.0
            rating_norm = float(m.rating_avg) / 10.0
            score = 0.60 * jaccard + 0.25 * rating_norm + lang_bonus
            results.append({"movie": m, "score": round(score, 4)})
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:limit]
