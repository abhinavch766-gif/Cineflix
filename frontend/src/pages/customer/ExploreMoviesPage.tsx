import { useEffect, useState } from "react";
import { Filter, Search } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import { MovieCard } from "../../components/ui/MovieCard";
import { MovieCardSkeleton } from "../../components/ui/Skeleton";
import { useCity } from "../../hooks/useCity";
import type { Genre, Movie } from "../../types";

export function ExploreMoviesPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { selectedCityId } = useCity();

  const [movies, setMovies] = useState<Movie[]>([]);
  const [genres, setGenres] = useState<Genre[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [statusFilter, setStatusFilter] = useState(searchParams.get("status") || "");
  const [genreFilter, setGenreFilter] = useState(searchParams.get("genre") || "");
  const [languageFilter, setLanguageFilter] = useState(searchParams.get("language") || "");
  const [ordering, setOrdering] = useState("-popularity_score");

  useEffect(() => {
    api.get<{ results?: Genre[] } | Genre[]>("/movies/genres/").then((res) => {
      const list = Array.isArray(res.data) ? res.data : res.data.results || [];
      setGenres(list);
    });
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      setLoading(true);
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (statusFilter) params.set("status", statusFilter);
      if (genreFilter) params.set("genre", genreFilter);
      if (languageFilter) params.set("language", languageFilter);
      if (selectedCityId && statusFilter !== "UPCOMING") {
        // Optional city filter only when searching active shows
      }
      params.set("ordering", ordering);

      api
        .get<{ results: Movie[] }>(`/movies/?${params.toString()}`)
        .then((res) => setMovies(res.data.results || []))
        .catch(() => setMovies([]))
        .finally(() => setLoading(false));
    }, 220);
    return () => clearTimeout(timer);
  }, [search, statusFilter, genreFilter, languageFilter, ordering, selectedCityId]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 className="font-display text-3xl font-extrabold text-white">Explore Movies</h1>
          <p className="mt-1 text-sm text-zinc-400">
            Search, filter by genre or language, and discover showtimes
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {["", "NOW_SHOWING", "UPCOMING"].map((st) => (
            <button
              key={st || "ALL"}
              type="button"
              onClick={() => {
                setStatusFilter(st);
                if (st) setSearchParams({ status: st });
                else setSearchParams({});
              }}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                statusFilter === st
                  ? "bg-[#E50914] text-white shadow-glow"
                  : "border border-white/10 bg-[#14141C] text-zinc-300 hover:border-white/25"
              }`}
            >
              {st === "" ? "All Movies" : st === "NOW_SHOWING" ? "Now Showing" : "Upcoming"}
            </button>
          ))}
        </div>
      </div>

      {/* Filters Bar */}
      <div className="mb-8 grid grid-cols-1 gap-3 rounded-2xl border border-white/10 bg-[#14141C] p-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="absolute left-3.5 top-3 h-4 w-4 text-zinc-500" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search movie, director..."
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] py-2.5 pl-10 pr-3 text-sm text-white placeholder:text-zinc-600 focus:border-[#E50914] focus:outline-none"
          />
        </div>

        <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-[#0A0A0F] px-3">
          <Filter className="h-4 w-4 text-zinc-500" />
          <select
            aria-label="Filter by genre"
            value={genreFilter}
            onChange={(e) => setGenreFilter(e.target.value)}
            className="w-full bg-transparent py-2.5 text-sm text-white focus:outline-none"
          >
            <option value="" className="bg-[#14141C]">All Genres</option>
            {genres.map((g) => (
              <option key={g.id} value={g.slug} className="bg-[#14141C]">
                {g.name}
              </option>
            ))}
          </select>
        </div>

        <select
          aria-label="Filter by language"
          value={languageFilter}
          onChange={(e) => setLanguageFilter(e.target.value)}
          className="rounded-xl border border-white/10 bg-[#0A0A0F] px-3 py-2.5 text-sm text-white focus:border-[#E50914] focus:outline-none"
        >
          <option value="" className="bg-[#14141C]">All Languages</option>
          {["English", "Hindi", "Tamil", "Telugu"].map((lang) => (
            <option key={lang} value={lang} className="bg-[#14141C]">
              {lang}
            </option>
          ))}
        </select>

        <select
          aria-label="Sort movies"
          value={ordering}
          onChange={(e) => setOrdering(e.target.value)}
          className="rounded-xl border border-white/10 bg-[#0A0A0F] px-3 py-2.5 text-sm text-white focus:border-[#E50914] focus:outline-none"
        >
          <option value="-popularity_score" className="bg-[#14141C]">Sort: Most Popular</option>
          <option value="-rating_avg" className="bg-[#14141C]">Sort: Highest Rated</option>
          <option value="-release_date" className="bg-[#14141C]">Sort: Newest Release</option>
          <option value="title" className="bg-[#14141C]">Sort: Title (A–Z)</option>
        </select>
      </div>

      {loading ? (
        <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 lg:grid-cols-5">
          {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((i) => (
            <MovieCardSkeleton key={i} />
          ))}
        </div>
      ) : movies.length === 0 ? (
        <div className="rounded-3xl border border-white/10 bg-[#14141C] p-12 text-center">
          <p className="text-lg font-semibold text-white">No movies match your filters</p>
          <p className="mt-1 text-sm text-zinc-400">Try clearing your search or selecting another genre.</p>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
          {movies.map((m) => (
            <MovieCard key={m.id} movie={m} />
          ))}
        </div>
      )}
    </div>
  );
}
