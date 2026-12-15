import React, { useEffect, useMemo, useState } from "react";
import {
  Bookmark,
  Calendar,
  CheckCircle2,
  Clock,
  MapPin,
  Play,
  Star,
  Ticket,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, getApiErrorMessage } from "../../api/client";
import { Modal } from "../../components/ui/Modal";
import { MovieCard } from "../../components/ui/MovieCard";
import { useAuth } from "../../hooks/useAuth";
import { useCity } from "../../hooks/useCity";
import { useToast } from "../../hooks/useToast";
import type { Movie, ReviewItem, Show } from "../../types";
import { FALLBACK_POSTER, formatShowDateTime, getYoutubeEmbedUrl } from "../../utils/format";

export function MovieDetailPage() {
  const { lookup } = useParams<{ lookup: string }>();
  const { user } = useAuth();
  const { selectedCityId, selectedCity } = useCity();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [movie, setMovie] = useState<Movie | null>(null);
  const [shows, setShows] = useState<Show[]>([]);
  const [reviews, setReviews] = useState<ReviewItem[]>([]);
  const [similar, setSimilar] = useState<Movie[]>([]);
  const [inWatchlist, setInWatchlist] = useState(false);
  const [trailerOpen, setTrailerOpen] = useState(false);
  const [selectedDate, setSelectedDate] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const [reviewRating, setReviewRating] = useState(9);
  const [reviewTitle, setReviewTitle] = useState("");
  const [reviewComment, setReviewComment] = useState("");
  const [submittingReview, setSubmittingReview] = useState(false);

  useEffect(() => {
    if (!lookup) return;
    setLoading(true);
    api
      .get<Movie>(`/movies/${lookup}/`)
      .then(async (res) => {
        const m = res.data;
        setMovie(m);
        const cityQ = selectedCityId ? `&city=${selectedCityId}` : "";
        const [showsRes, revRes, simRes] = await Promise.all([
          api.get<Show[]>(`/shows/?movie=${m.id}${cityQ}`),
          api.get<ReviewItem[]>(`/reviews/movies/${m.id}/`),
          api.get<Array<{ movie: Movie }>>(`/recommendations/similar/${m.id}/?limit=4`),
        ]);
        const showList = showsRes.data || [];
        setShows(showList);
        if (showList.length > 0) {
          setSelectedDate(showList[0].start_time.slice(0, 10));
        }
        setReviews(revRes.data || []);
        setSimilar((simRes.data || []).map((x) => x.movie));

        if (user) {
          api
            .get<Array<{ movie: number }>>("/reviews/watchlist/")
            .then((wRes) => {
              setInWatchlist((wRes.data || []).some((w) => w.movie === m.id));
            })
            .catch(() => {});
        }
      })
      .catch(() => showToast("Failed to load movie details.", "error"))
      .finally(() => setLoading(false));
  }, [lookup, selectedCityId, user?.id]);

  const availableDates = useMemo(() => {
    const dates = Array.from(new Set(shows.map((s) => s.start_time.slice(0, 10))));
    return dates.sort();
  }, [shows]);

  const theatreGroupedShows = useMemo(() => {
    const filtered = selectedDate
      ? shows.filter((s) => s.start_time.slice(0, 10) === selectedDate)
      : shows;

    const groups: Record<number, { theatreName: string; address: string; city: string; shows: Show[] }> = {};
    for (const s of filtered) {
      if (!groups[s.theatre_id]) {
        groups[s.theatre_id] = {
          theatreName: s.theatre_name,
          address: s.theatre_address,
          city: s.city_name,
          shows: [],
        };
      }
      groups[s.theatre_id].shows.push(s);
    }
    return Object.entries(groups);
  }, [shows, selectedDate]);

  const toggleWatchlist = async () => {
    if (!user) {
      navigate("/login", { state: { from: `/movies/${lookup}` } });
      return;
    }
    if (!movie) return;
    try {
      const res = await api.post<{ saved: boolean }>("/reviews/watchlist/", { movie_id: movie.id });
      setInWatchlist(res.data.saved);
      showToast(res.data.saved ? "Added to your Watchlist." : "Removed from Watchlist.", "success");
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleReviewSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!movie) return;
    setSubmittingReview(true);
    try {
      const res = await api.post<ReviewItem>(`/reviews/movies/${movie.id}/`, {
        rating: reviewRating,
        title: reviewTitle,
        comment: reviewComment,
      });
      setReviews((prev) => [res.data, ...prev.filter((r) => r.id !== res.data.id)]);
      setReviewTitle("");
      setReviewComment("");
      showToast("Review published!", "success");
    } catch (err) {
      showToast(getApiErrorMessage(err, "Could not submit review."), "error");
    } finally {
      setSubmittingReview(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="h-96 animate-pulse rounded-3xl bg-[#14141C]" />
      </div>
    );
  }

  if (!movie) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-20 text-center">
        <h1 className="font-display text-2xl font-bold text-white">Movie not found</h1>
        <Link to="/explore" className="mt-4 inline-block text-sm text-[#E50914] hover:underline">
          Return to Explore
        </Link>
      </div>
    );
  }

  const embedUrl = getYoutubeEmbedUrl(movie.trailer_url);

  return (
    <div className="pb-16">
      {/* Movie Hero Backdrop */}
      <section className="relative overflow-hidden border-b border-white/10 bg-[#0D0D15]">
        <div
          className="pointer-events-none absolute inset-0 bg-cover bg-center opacity-25"
          style={{ backgroundImage: `url(${movie.backdrop_url || movie.poster_url || FALLBACK_POSTER})` }}
        />
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#0A0A0F] via-[#0A0A0F]/85 to-black/50" />

        <div className="relative z-10 mx-auto flex max-w-7xl flex-col gap-8 px-4 py-12 sm:px-6 md:flex-row lg:px-8">
          <img
            src={movie.poster_url || FALLBACK_POSTER}
            alt={movie.title}
            onError={(e) => {
              (e.currentTarget as HTMLImageElement).src = FALLBACK_POSTER;
            }}
            className="h-80 w-56 shrink-0 self-center rounded-2xl border border-white/15 object-cover shadow-card md:self-start"
          />

          <div className="flex-1 space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              {movie.genres.map((g) => (
                <span
                  key={g.id}
                  className="rounded-full border border-white/15 bg-white/5 px-3 py-0.5 text-xs font-medium text-zinc-200"
                >
                  {g.name}
                </span>
              ))}
            </div>

            <h1 className="font-display text-3xl font-extrabold text-white sm:text-5xl">
              {movie.title}
            </h1>
            {movie.tagline && <p className="text-base italic text-zinc-300">“{movie.tagline}”</p>}

            <div className="flex flex-wrap items-center gap-4 text-sm text-zinc-300">
              <span className="inline-flex items-center gap-1 rounded-lg bg-amber-500/15 px-2.5 py-1 font-bold text-amber-400">
                <Star className="h-4 w-4 fill-amber-400" />
                {Number(movie.rating_avg).toFixed(1)} / 10
              </span>
              <span className="flex items-center gap-1.5">
                <Clock className="h-4 w-4 text-zinc-400" />
                {movie.runtime_mins} mins
              </span>
              <span>• {movie.language}</span>
              <span>• {movie.certification}</span>
              <span>• {movie.release_date}</span>
            </div>

            <p className="max-w-3xl text-sm leading-relaxed text-zinc-300">{movie.synopsis}</p>

            {(movie.director || (movie.cast_list && movie.cast_list.length > 0)) && (
              <div className="grid grid-cols-1 gap-2 pt-1 text-xs text-zinc-400 sm:grid-cols-2">
                {movie.director && (
                  <p>
                    <span className="font-semibold text-zinc-200">Director:</span> {movie.director}
                  </p>
                )}
                {movie.cast_list && movie.cast_list.length > 0 && (
                  <p>
                    <span className="font-semibold text-zinc-200">Cast:</span> {movie.cast_list.join(", ")}
                  </p>
                )}
              </div>
            )}

            <div className="flex flex-wrap gap-3 pt-3">
              <a
                href="#showtimes"
                className="inline-flex items-center gap-2 rounded-xl bg-[#E50914] px-6 py-3 text-sm font-bold text-white shadow-glow transition hover:bg-[#FF2E38]"
              >
                <Ticket className="h-4 w-4" />
                Select Showtime
              </a>
              {embedUrl && (
                <button
                  type="button"
                  onClick={() => setTrailerOpen(true)}
                  className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-5 py-3 text-sm font-semibold text-white hover:bg-white/10"
                >
                  <Play className="h-4 w-4" />
                  Watch Trailer
                </button>
              )}
              <button
                type="button"
                onClick={toggleWatchlist}
                className={`inline-flex items-center gap-2 rounded-xl border px-4 py-3 text-sm font-semibold transition ${
                  inWatchlist
                    ? "border-[#E50914] bg-[#E50914]/15 text-[#FF4D57]"
                    : "border-white/15 bg-white/5 text-zinc-200 hover:bg-white/10"
                }`}
              >
                <Bookmark className={`h-4 w-4 ${inWatchlist ? "fill-current" : ""}`} />
                {inWatchlist ? "Saved in Watchlist" : "Add to Watchlist"}
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Date-wise Theatre & Showtime Matrix */}
      <section id="showtimes" className="mx-auto mt-10 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-display text-2xl font-bold text-white">
              Showtimes {selectedCity ? `in ${selectedCity.name}` : ""}
            </h2>
            <p className="text-sm text-zinc-400">
              Select a date and showtime to enter the live interactive auditorium seat map
            </p>
          </div>

          {availableDates.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {availableDates.map((d) => {
                const label = new Date(`${d}T00:00:00`).toLocaleDateString("en-IN", {
                  weekday: "short",
                  day: "numeric",
                  month: "short",
                });
                return (
                  <button
                    key={d}
                    type="button"
                    onClick={() => setSelectedDate(d)}
                    className={`flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold transition ${
                      selectedDate === d
                        ? "bg-[#E50914] text-white shadow-glow"
                        : "border border-white/10 bg-[#14141C] text-zinc-300 hover:border-white/25"
                    }`}
                  >
                    <Calendar className="h-3.5 w-3.5" />
                    {label}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {theatreGroupedShows.length === 0 ? (
          <div className="rounded-2xl border border-white/10 bg-[#14141C] p-10 text-center">
            <p className="text-base font-semibold text-white">
              No scheduled showtimes found {selectedCity ? `in ${selectedCity.name}` : ""}.
            </p>
            <p className="mt-1 text-sm text-zinc-400">
              Try switching your city from the top navbar or check back soon for upcoming releases.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {theatreGroupedShows.map(([tid, group]) => (
              <div
                key={tid}
                className="rounded-2xl border border-white/10 bg-[#14141C] p-5 sm:p-6"
              >
                <div className="mb-4 flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
                  <div>
                    <h3 className="font-display text-lg font-bold text-white">{group.theatreName}</h3>
                    <p className="flex items-center gap-1 text-xs text-zinc-400">
                      <MapPin className="h-3.5 w-3.5 text-[#E50914]" />
                      {group.address} • {group.city}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap gap-3">
                  {group.shows.map((s) => {
                    const { time } = formatShowDateTime(s.start_time);
                    const soldOut = s.available_seats === 0;
                    const fillingFast = s.available_seats > 0 && s.available_seats <= Math.ceil(s.total_seats * 0.25);
                    return (
                      <Link
                        key={s.id}
                        to={soldOut ? "#" : `/shows/${s.id}/seats`}
                        aria-disabled={soldOut}
                        className={`group rounded-xl border px-4 py-2.5 text-left transition ${
                          soldOut
                            ? "cursor-not-allowed border-white/5 bg-white/[0.02] opacity-50"
                            : "border-emerald-500/35 bg-emerald-500/5 hover:border-[#E50914] hover:bg-[#E50914]/15"
                        }`}
                      >
                        <div className="text-sm font-bold text-white group-hover:text-[#FF4D57]">
                          {time}
                        </div>
                        <div className="mt-0.5 text-[11px] text-zinc-400">
                          {s.screen_name} · {s.format}
                        </div>
                        <div
                          className={`mt-1 text-[10px] font-semibold ${
                            soldOut
                              ? "text-zinc-500"
                              : fillingFast
                              ? "text-amber-400"
                              : "text-emerald-400"
                          }`}
                        >
                          {soldOut ? "Sold Out" : `${s.available_seats} seats left`}
                        </div>
                      </Link>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Reviews & Ratings */}
      <section className="mx-auto mt-14 max-w-7xl px-4 sm:px-6 lg:px-8">
        <h2 className="mb-6 font-display text-2xl font-bold text-white">Audience Reviews</h2>
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
          <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
            <h3 className="font-display text-base font-bold text-white">Write a Review</h3>
            {user ? (
              <form onSubmit={handleReviewSubmit} className="mt-4 space-y-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-zinc-400">
                    Your Rating: <span className="font-bold text-amber-400">{reviewRating}/10</span>
                  </label>
                  <input
                    type="range"
                    min={1}
                    max={10}
                    value={reviewRating}
                    onChange={(e) => setReviewRating(Number(e.target.value))}
                    className="w-full accent-[#E50914]"
                  />
                </div>
                <input
                  type="text"
                  value={reviewTitle}
                  onChange={(e) => setReviewTitle(e.target.value)}
                  placeholder="Headline (e.g. Must watch in IMAX)"
                  className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3 py-2 text-sm text-white focus:border-[#E50914] focus:outline-none"
                />
                <textarea
                  required
                  rows={3}
                  value={reviewComment}
                  onChange={(e) => setReviewComment(e.target.value)}
                  placeholder="Share your experience..."
                  className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3 py-2 text-sm text-white focus:border-[#E50914] focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={submittingReview}
                  className="w-full rounded-xl bg-[#E50914] py-2.5 text-sm font-bold text-white hover:bg-[#FF2E38] disabled:opacity-50"
                >
                  {submittingReview ? "Submitting..." : "Publish Review"}
                </button>
              </form>
            ) : (
              <p className="mt-3 text-sm text-zinc-400">
                <Link to="/login" className="font-semibold text-[#E50914] hover:underline">
                  Sign in
                </Link>{" "}
                to rate and review this movie.
              </p>
            )}
          </div>

          <div className="space-y-3 lg:col-span-2">
            {reviews.length === 0 ? (
              <div className="rounded-2xl border border-white/10 bg-[#14141C] p-8 text-center text-sm text-zinc-400">
                Be the first to review {movie.title}!
              </div>
            ) : (
              reviews.map((rev) => (
                <div key={rev.id} className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-white">{rev.user_name}</span>
                      {rev.is_verified_booking && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-400">
                          <CheckCircle2 className="h-3 w-3" /> Verified Booking
                        </span>
                      )}
                    </div>
                    <span className="flex items-center gap-1 text-sm font-bold text-amber-400">
                      <Star className="h-4 w-4 fill-amber-400" />
                      {rev.rating}/10
                    </span>
                  </div>
                  {rev.title && <p className="mt-2 font-semibold text-zinc-100">{rev.title}</p>}
                  <p className="mt-1 text-sm text-zinc-300">{rev.comment}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </section>

      {/* Similar Movies */}
      {similar.length > 0 && (
        <section className="mx-auto mt-14 max-w-7xl px-4 sm:px-6 lg:px-8">
          <h2 className="mb-6 font-display text-2xl font-bold text-white">You May Also Like</h2>
          <div className="grid grid-cols-2 gap-5 sm:grid-cols-4">
            {similar.map((m) => (
              <MovieCard key={m.id} movie={m} />
            ))}
          </div>
        </section>
      )}

      {/* Trailer Modal */}
      <Modal open={trailerOpen} onClose={() => setTrailerOpen(false)} title={`${movie.title} — Official Trailer`} maxWidthClass="max-w-4xl">
        {embedUrl ? (
          <div className="aspect-video w-full overflow-hidden rounded-xl bg-black">
            <iframe
              src={embedUrl}
              title={`${movie.title} Trailer`}
              allow="autoplay; encrypted-media"
              allowFullScreen
              className="h-full w-full"
            />
          </div>
        ) : (
          <p className="text-sm text-zinc-400">Trailer unavailable.</p>
        )}
      </Modal>
    </div>
  );
}
