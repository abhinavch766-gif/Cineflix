import { motion } from "framer-motion";
import { Clock, Sparkles, Star } from "lucide-react";
import { Link } from "react-router-dom";
import type { Movie } from "../../types";
import { FALLBACK_POSTER } from "../../utils/format";

interface MovieCardProps {
  movie: Movie;
  reasonTag?: string;
}

export function MovieCard({ movie, reasonTag }: MovieCardProps) {
  return (
    <motion.div
      whileHover={{ y: -6 }}
      transition={{ duration: 0.2 }}
      className="group relative flex flex-col overflow-hidden rounded-2xl border border-white/10 bg-[#14141C] shadow-card transition-colors hover:border-[#E50914]/60"
    >
      <Link to={`/movies/${movie.slug}`} className="relative block aspect-[2/3] overflow-hidden bg-zinc-900">
        <img
          src={movie.poster_url || FALLBACK_POSTER}
          alt={movie.title}
          loading="lazy"
          onError={(e) => {
            (e.currentTarget as HTMLImageElement).src = FALLBACK_POSTER;
          }}
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[#0A0A0F] via-transparent to-black/30 opacity-90" />

        <div className="absolute left-3 top-3 flex flex-wrap items-center gap-1.5">
          <span className="rounded-md bg-black/75 px-2 py-0.5 text-[11px] font-semibold text-zinc-200 backdrop-blur-sm">
            {movie.certification}
          </span>
          {movie.status === "UPCOMING" && (
            <span className="rounded-md bg-amber-500/90 px-2 py-0.5 text-[11px] font-bold text-black">
              COMING SOON
            </span>
          )}
        </div>

        <div className="absolute right-3 top-3 flex items-center gap-1 rounded-full bg-black/80 px-2.5 py-1 text-xs font-semibold text-amber-400 backdrop-blur-sm">
          <Star className="h-3.5 w-3.5 fill-amber-400" />
          <span>{Number(movie.rating_avg).toFixed(1)}</span>
        </div>

        {reasonTag && (
          <div className="absolute bottom-3 left-3 right-3 flex items-center gap-1.5 rounded-lg bg-[#E50914]/90 px-2.5 py-1 text-[11px] font-medium text-white shadow">
            <Sparkles className="h-3 w-3 shrink-0" />
            <span className="truncate">{reasonTag}</span>
          </div>
        )}
      </Link>

      <div className="flex flex-1 flex-col justify-between p-4">
        <div>
          <Link to={`/movies/${movie.slug}`}>
            <h3 className="line-clamp-1 font-display text-base font-bold text-white transition group-hover:text-[#FF2E38]">
              {movie.title}
            </h3>
          </Link>
          <p className="mt-1 line-clamp-1 text-xs text-zinc-400">
            {movie.genres.map((g) => g.name).join(" • ") || "Feature Film"}
          </p>
        </div>

        <div className="mt-3 flex items-center justify-between border-t border-white/5 pt-3 text-xs text-zinc-400">
          <span className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" />
            {movie.runtime_mins}m • {movie.language}
          </span>
          <Link
            to={`/movies/${movie.slug}`}
            className="font-semibold text-[#E50914] transition hover:text-[#FF2E38]"
          >
            Book →
          </Link>
        </div>
      </div>
    </motion.div>
  );
}
