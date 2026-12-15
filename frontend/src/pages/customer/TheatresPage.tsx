import { useEffect, useState } from "react";
import { Building2, MapPin, Monitor, Phone } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { useCity } from "../../hooks/useCity";
import type { Theatre } from "../../types";

export function TheatresPage() {
  const { selectedCityId, selectedCity } = useCity();
  const [theatres, setTheatres] = useState<Theatre[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    const query = selectedCityId ? `?city=${selectedCityId}` : "";
    api
      .get<{ results: Theatre[] }>(`/theatres/${query}`)
      .then((res) => setTheatres(res.data.results || []))
      .catch(() => setTheatres([]))
      .finally(() => setLoading(false));
  }, [selectedCityId]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="font-display text-3xl font-extrabold text-white">
          CINEFLIX Cinemas {selectedCity ? `in ${selectedCity.name}` : "Across India"}
        </h1>
        <p className="mt-1 text-sm text-zinc-400">
          Explore IMAX Laser, Dolby Atmos, and 4DX luxury auditoriums
        </p>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-48 animate-pulse rounded-2xl bg-[#14141C]" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          {theatres.map((t) => (
            <div
              key={t.id}
              className="flex flex-col justify-between rounded-2xl border border-white/10 bg-[#14141C] p-6 transition hover:border-[#E50914]/50"
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="flex items-center gap-2 font-display text-xl font-bold text-white">
                      <Building2 className="h-5 w-5 text-[#E50914]" />
                      {t.name}
                    </h2>
                    <p className="mt-1 flex items-center gap-1.5 text-sm text-zinc-400">
                      <MapPin className="h-3.5 w-3.5 shrink-0 text-zinc-500" />
                      {t.address} ({t.city_name})
                    </p>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap gap-2">
                  {t.amenities.map((a) => (
                    <span
                      key={a}
                      className="rounded-lg border border-white/10 bg-white/[0.03] px-2.5 py-1 text-xs font-medium text-zinc-300"
                    >
                      {a}
                    </span>
                  ))}
                </div>

                <div className="mt-4 space-y-1.5 border-t border-white/5 pt-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
                    Auditoriums ({t.screens.length})
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {t.screens.map((s) => (
                      <span
                        key={s.id}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-[#1C1C28] px-2.5 py-1 text-xs text-zinc-200"
                      >
                        <Monitor className="h-3.5 w-3.5 text-[#E50914]" />
                        {s.name} · {s.screen_type} ({s.seat_capacity} seats)
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-white/5 pt-4 text-xs text-zinc-400">
                <span className="flex items-center gap-1.5">
                  <Phone className="h-3.5 w-3.5" />
                  {t.contact_phone || "+91-22-4000-9000"}
                </span>
                <Link to="/explore" className="font-semibold text-[#E50914] hover:underline">
                  Browse Movies →
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
