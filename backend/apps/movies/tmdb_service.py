import datetime
from typing import Any, Dict, List

import requests
from django.conf import settings
from django.db import transaction
from django.utils.text import slugify

from .models import Genre, Movie, MovieGenre


class TMDBConfigurationError(Exception):
    """Raised when TMDB API key is missing or invalid."""


class TMDBClient:
    """Thin client for TMDB v3 REST API with v3 api_key and v4 Bearer support."""

    def __init__(self, api_key: str = None):
        self.api_key = (api_key or settings.TMDB_API_KEY or "").strip()
        self.base_url = settings.TMDB_BASE_URL.rstrip("/")
        self.image_base = settings.TMDB_IMAGE_BASE.rstrip("/")

    def _get(self, path: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        if not self.api_key:
            raise TMDBConfigurationError(
                "TMDB_API_KEY is not configured in environment variables."
            )
        headers = {"Accept": "application/json"}
        query = dict(params or {})
        # Support either TMDB v4 Read Access Token (JWT-style) or v3 api_key
        if len(self.api_key) > 40:
            headers["Authorization"] = f"Bearer {self.api_key}"
        else:
            query["api_key"] = self.api_key

        resp = requests.get(
            f"{self.base_url}{path}",
            params=query,
            headers=headers,
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()

    def sync_genres(self) -> int:
        data = self._get("/genre/movie/list", {"language": "en-US"})
        count = 0
        for g in data.get("genres", []):
            Genre.objects.update_or_create(
                tmdb_id=g["id"],
                defaults={"name": g["name"], "slug": slugify(g["name"])},
            )
            count += 1
        return count

    def sync_movies(self, category: str = "now_playing", limit: int = 10) -> List[Movie]:
        self.sync_genres()
        endpoint = "/movie/now_playing" if category == "now_playing" else "/movie/upcoming"
        status_val = Movie.NOW_SHOWING if category == "now_playing" else Movie.UPCOMING
        payload = self._get(endpoint, {"language": "en-US", "page": 1})
        synced: List[Movie] = []

        for item in payload.get("results", [])[:limit]:
            tmdb_id = item["id"]
            details = self._get(
                f"/movie/{tmdb_id}",
                {"append_to_response": "videos,credits"},
            )
            trailer_url = ""
            for vid in details.get("videos", {}).get("results", []):
                if vid.get("site") == "YouTube" and vid.get("type") in ("Trailer", "Teaser"):
                    trailer_url = f"https://www.youtube.com/watch?v={vid['key']}"
                    break

            director = ""
            for crew in details.get("credits", {}).get("crew", []):
                if crew.get("job") == "Director":
                    director = crew.get("name", "")
                    break

            cast_list = [
                c.get("name")
                for c in details.get("credits", {}).get("cast", [])[:6]
                if c.get("name")
            ]

            rel_raw = details.get("release_date") or "2026-01-01"
            try:
                rel_date = datetime.date.fromisoformat(rel_raw)
            except ValueError:
                rel_date = datetime.date(2026, 1, 1)

            poster_path = details.get("poster_path")
            backdrop_path = details.get("backdrop_path")
            lang_map = {"en": "English", "hi": "Hindi", "ta": "Tamil", "te": "Telugu"}
            lang_code = details.get("original_language", "en")

            with transaction.atomic():
                movie, _ = Movie.objects.update_or_create(
                    tmdb_id=tmdb_id,
                    defaults={
                        "title": details.get("title") or item.get("title"),
                        "tagline": (details.get("tagline") or "")[:255],
                        "synopsis": details.get("overview") or "No synopsis available.",
                        "runtime_mins": details.get("runtime") or 125,
                        "release_date": rel_date,
                        "language": lang_map.get(lang_code, lang_code.upper()),
                        "director": director[:150],
                        "cast_list": cast_list,
                        "poster_url": f"{self.image_base}{poster_path}" if poster_path else "",
                        "backdrop_url": (
                            f"https://image.tmdb.org/t/p/w1280{backdrop_path}"
                            if backdrop_path
                            else ""
                        ),
                        "trailer_url": trailer_url,
                        "rating_avg": round(float(details.get("vote_average") or 7.0), 1),
                        "rating_count": int(details.get("vote_count") or 0),
                        "popularity_score": float(details.get("popularity") or 50.0),
                        "status": status_val,
                    },
                )
                for g in details.get("genres", []):
                    genre_obj, _ = Genre.objects.get_or_create(
                        tmdb_id=g["id"],
                        defaults={"name": g["name"], "slug": slugify(g["name"])},
                    )
                    MovieGenre.objects.get_or_create(movie=movie, genre=genre_obj)
            synced.append(movie)

        return synced
