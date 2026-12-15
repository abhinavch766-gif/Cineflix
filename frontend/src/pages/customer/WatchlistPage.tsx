import { useEffect, useState } from "react";
import { Bookmark } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { MovieCard } from "../../components/ui/MovieCard";
import type { Movie } from "../../types";

export function WatchlistPage() {
  const [items, setItems] = useState<Array<{ id: number; movie_detail: Movie }>>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<Array<{ id: number; movie_detail: Movie }>>("/reviews/watchlist/")
      .then((res) => setItems(res.data || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="flex items-center gap-2 font-display text-3xl font-extrabold text-white">
          <Bookmark className="h-7 w-7 text-[#E50914]" /> My Watchlist
        </h1>
        <p className="mt-1 text-sm text-zinc-400">Saved movies also refine your Hybrid Recommendations</p>
      </div>

      {loading ? (
        <div className="h-64 animate-pulse rounded-3xl bg-[#14141C]" />
      ) : items.length === 0 ? (
        <div className="rounded-3xl border border-white/10 bg-[#14141C] p-12 text-center">
          <p className="text-lg font-bold text-white">Your watchlist is empty</p>
          <Link to="/explore" className="mt-4 inline-block rounded-xl bg-[#E50914] px-5 py-2.5 text-sm font-bold text-white">
            Explore Movies
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 lg:grid-cols-5">
          {items.map((w) => (
            <MovieCard key={w.id} movie={w.movie_detail} />
          ))}
        </div>
      )}
    </div>
  );
}
