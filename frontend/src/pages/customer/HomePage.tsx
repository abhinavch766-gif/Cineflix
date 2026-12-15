import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Calendar, ChevronRight, Flame, Play, Sparkles, Star, Ticket } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { MovieCard } from "../../components/ui/MovieCard";
import { MovieCardSkeleton } from "../../components/ui/Skeleton";
import { useAuth } from "../../hooks/useAuth";
import { useCity } from "../../hooks/useCity";
import type { Movie, RecommendationItem } from "../../types";
import { FALLBACK_POSTER } from "../../utils/format";

export function HomePage() {
  const { user } = useAuth();
  const { selectedCityId, selectedCity } = useCity();

  const [featured, setFeatured] = useState<Movie[]>([]);
  const [activeHero, setActiveHero] = useState(0);
  const [nowShowing, setNowShowing] = useState<Movie[]>([]);
  const [upcoming, setUpcoming] = useState<Movie[]>([]);
  const [recommendations, setRecommendations] = useState<RecommendationItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    const cityParam = selectedCityId ? `&city=${selectedCityId}` : "";
    Promise.all([
      api.get<{ results: Movie[] }>("/movies/?status=NOW_SHOWING"),
      api.get<{ results: Movie[] }>("/movies/?status=UPCOMING"),
      api.get<RecommendationItem[]>(`/recommendations/?limit=5${cityParam}`),
    ])
      .then(([nowRes, upRes, recRes]) => {
        if (cancelled) return;
        const nowMovies = nowRes.data.results || [];
        setNowShowing(nowMovies);
        setFeatured(nowMovies.filter((m) => m.is_featured).slice(0, 4).length ? nowMovies.filter((m) => m.is_featured).slice(0, 4) : nowMovies.slice(0, 3));
        setUpcoming(upRes.data.results || []);
        setRecommendations(recRes.data || []);
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedCityId, user?.id]);

  useEffect(() => {
    if (featured.length <= 1) return;
    const timer = setInterval(() => {
      setActiveHero((prev) => (prev + 1) % featured.length);
    }, 6500);
    return () => clearInterval(timer);
  }, [featured.length]);

  const heroMovie = featured[activeHero] || nowShowing[0];

  return (
    <div className="space-y-14 pb-12">
      {/* Cinematic Hero Banner */}
      <section className="relative overflow-hidden border-b border-white/10 bg-[#0D0D15]">
        {heroMovie ? (
          <div className="relative mx-auto max-w-7xl px-4 py-12 sm:px-6 sm:py-20 lg:px-8">
            <div
              className="pointer-events-none absolute inset-0 bg-cover bg-center opacity-30 transition-all duration-700"
              style={{
                backgroundImage: `url(${heroMovie.backdrop_url || heroMovie.poster_url || FALLBACK_POSTER})`,
              }}
            />
            <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#0A0A0F] via-[#0A0A0F]/90 to-transparent" />
            <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#0A0A0F] via-transparent to-[#0A0A0F]/40" />

            <motion.div
              key={heroMovie.id}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45 }}
              className="relative z-10 max-w-2xl space-y-5"
            >
              <div className="inline-flex items-center gap-2 rounded-full border border-[#E50914]/40 bg-[#E50914]/15 px-3.5 py-1 text-xs font-semibold text-[#FF4D57]">
                <Flame className="h-3.5 w-3.5" />
                Featured in {selectedCity ? selectedCity.name : "CINEFLIX"}
              </div>

              <h1 className="font-display text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl">
                {heroMovie.title}
              </h1>

              {heroMovie.tagline && (
                <p className="text-lg font-medium text-zinc-300">{heroMovie.tagline}</p>
              )}

              <div className="flex flex-wrap items-center gap-3 text-sm text-zinc-300">
                <span className="inline-flex items-center gap-1 rounded-md bg-amber-500/15 px-2.5 py-0.5 font-bold text-amber-400">
                  <Star className="h-4 w-4 fill-amber-400" />
                  {Number(heroMovie.rating_avg).toFixed(1)}/10
                </span>
                <span className="rounded-md border border-white/15 px-2 py-0.5 text-xs font-semibold">
                  {heroMovie.certification}
                </span>
                <span>{heroMovie.runtime_mins} mins</span>
                <span>•</span>
                <span>{heroMovie.language}</span>
                <span>•</span>
                <span className="text-zinc-400">{heroMovie.genres.map((g) => g.name).join(", ")}</span>
              </div>

              <div className="flex flex-wrap items-center gap-3 pt-2">
                <Link
                  to={`/movies/${heroMovie.slug}`}
                  className="inline-flex items-center gap-2 rounded-xl bg-[#E50914] px-6 py-3.5 text-sm font-bold text-white shadow-glow transition hover:bg-[#FF2E38]"
                >
                  <Ticket className="h-4 w-4" />
                  Book Tickets Now
                </Link>
                <Link
                  to={`/movies/${heroMovie.slug}`}
                  className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-5 py-3.5 text-sm font-semibold text-white backdrop-blur-md transition hover:bg-white/10"
                >
                  <Play className="h-4 w-4" />
                  Details & Trailer
                </Link>
              </div>

              {featured.length > 1 && (
                <div className="flex items-center gap-2 pt-3">
                  {featured.map((m, idx) => (
                    <button
                      key={m.id}
                      type="button"
                      aria-label={`Show featured movie ${m.title}`}
                      onClick={() => setActiveHero(idx)}
                      className={`h-1.5 rounded-full transition-all ${
                        idx === activeHero ? "w-8 bg-[#E50914]" : "w-3 bg-white/25 hover:bg-white/40"
                      }`}
                    />
                  ))}
                </div>
              )}
            </motion.div>
          </div>
        ) : (
          <div className="mx-auto max-w-7xl px-4 py-24 sm:px-6 lg:px-8">
            <div className="h-56 animate-pulse rounded-3xl bg-white/5" />
          </div>
        )}
      </section>

      {/* Personalized / Hybrid Recommendations */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h2 className="flex items-center gap-2 font-display text-2xl font-bold text-white">
              <Sparkles className="h-5 w-5 text-[#E50914]" />
              {user ? `Recommended for ${user.full_name.split(" ")[0]}` : "Trending & Top Picks"}
            </h2>
            <p className="mt-1 text-sm text-zinc-400">
              Powered by our Hybrid Recommendation Engine (genre affinity, ratings & popularity)
            </p>
          </div>
          <Link to="/explore" className="flex items-center gap-1 text-sm font-semibold text-[#E50914] hover:underline">
            Explore All <ChevronRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
          {loading
            ? [1, 2, 3, 4, 5].map((i) => <MovieCardSkeleton key={i} />)
            : recommendations.map((rec) => (
                <MovieCard
                  key={rec.movie.id}
                  movie={rec.movie}
                  reasonTag={rec.reason_tags[0]}
                />
              ))}
        </div>
      </section>

      {/* Now Showing */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h2 className="font-display text-2xl font-bold text-white">Now Showing in Theatres</h2>
            <p className="mt-1 text-sm text-zinc-400">
              Real-time seat availability & dynamic showtimes
            </p>
          </div>
          <Link to="/explore?status=NOW_SHOWING" className="flex items-center gap-1 text-sm font-semibold text-[#E50914] hover:underline">
            View All <ChevronRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
          {loading
            ? [1, 2, 3, 4, 5].map((i) => <MovieCardSkeleton key={i} />)
            : nowShowing.slice(0, 10).map((m) => <MovieCard key={m.id} movie={m} />)}
        </div>
      </section>

      {/* Upcoming Releases */}
      {upcoming.length > 0 && (
        <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mb-6 flex items-center justify-between">
            <div>
              <h2 className="flex items-center gap-2 font-display text-2xl font-bold text-white">
                <Calendar className="h-5 w-5 text-amber-400" />
                Coming Soon
              </h2>
              <p className="mt-1 text-sm text-zinc-400">Add to your watchlist to get notified</p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
            {upcoming.map((m) => (
              <MovieCard key={m.id} movie={m} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
