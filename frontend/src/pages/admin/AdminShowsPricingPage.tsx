import React, { useEffect, useState } from "react";
import { Plus, Sliders } from "lucide-react";
import { api, getApiErrorMessage } from "../../api/client";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../hooks/useToast";
import type { Movie, Show, Theatre } from "../../types";
import { formatINR, formatShowDateTime } from "../../utils/format";

interface PricingRule {
  id: number;
  name: string;
  rule_type: string;
  screen_type: string;
  multiplier: string;
  flat_adjustment: string;
  min_price: string;
  max_price: string;
  is_active: boolean;
}

export function AdminShowsPricingPage() {
  const { showToast } = useToast();
  const [shows, setShows] = useState<Show[]>([]);
  const [rules, setRules] = useState<PricingRule[]>([]);
  const [movies, setMovies] = useState<Movie[]>([]);
  const [theatres, setTheatres] = useState<Theatre[]>([]);

  const [showModal, setShowModal] = useState(false);
  const [movieId, setMovieId] = useState("");
  const [screenId, setScreenId] = useState("");
  const [startTime, setStartTime] = useState("");
  const [basePrice, setBasePrice] = useState("260");

  const [overrideShowId, setOverrideShowId] = useState<number | null>(null);
  const [overrideCategory, setOverrideCategory] = useState("1");
  const [overridePrice, setOverridePrice] = useState("");

  const load = () => {
    Promise.all([
      api.get<{ results: Show[] }>("/shows/admin/"),
      api.get<{ results: PricingRule[] }>("/pricing/admin/rules/"),
      api.get<{ results: Movie[] }>("/movies/admin/"),
      api.get<{ results: Theatre[] }>("/theatres/admin/"),
    ]).then(([sRes, rRes, mRes, tRes]) => {
      setShows(sRes.data.results || []);
      setRules(rRes.data.results || []);
      setMovies(mRes.data.results || []);
      setTheatres(tRes.data.results || []);
      if (mRes.data.results?.length && !movieId) setMovieId(String(mRes.data.results[0].id));
      if (tRes.data.results?.[0]?.screens?.[0] && !screenId) {
        setScreenId(String(tRes.data.results[0].screens[0].id));
      }
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleScheduleShow = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/shows/admin/", {
        movie: Number(movieId),
        screen: Number(screenId),
        start_time: new Date(startTime).toISOString(),
        base_price: basePrice,
        language: "English",
        format: "2D",
      });
      showToast("Show scheduled & auditorium seats materialized!", "success");
      setShowModal(false);
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleToggleRule = async (rule: PricingRule) => {
    try {
      await api.patch(`/pricing/admin/rules/${rule.id}/`, { is_active: !rule.is_active });
      showToast(`Pricing rule "${rule.name}" ${!rule.is_active ? "enabled" : "paused"}.`, "info");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleSaveOverride = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!overrideShowId) return;
    try {
      await api.post(`/pricing/admin/shows/${overrideShowId}/override/`, {
        category_id: Number(overrideCategory),
        manual_override_price: overridePrice || null,
      });
      showToast("Manual price override applied.", "success");
      setOverrideShowId(null);
      setOverridePrice("");
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-white">Shows & Dynamic Pricing</h1>
          <p className="text-sm text-zinc-400">Schedule shows, manage multiplier rules, and apply manual price overrides</p>
        </div>
        <button
          type="button"
          onClick={() => setShowModal(true)}
          className="inline-flex items-center gap-2 rounded-xl bg-[#E50914] px-4 py-2 text-xs font-bold text-white shadow-glow"
        >
          <Plus className="h-4 w-4" /> Schedule Show
        </button>
      </div>

      {/* Pricing Rules */}
      <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
        <h2 className="mb-4 flex items-center gap-2 font-display text-base font-bold text-white">
          <Sliders className="h-4 w-4 text-[#E50914]" /> Active Dynamic Pricing Rules
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {rules.map((r) => (
            <div key={r.id} className="flex items-center justify-between rounded-xl border border-white/5 bg-[#0A0A0F] p-3.5 text-xs">
              <div>
                <p className="font-bold text-white">{r.name}</p>
                <p className="text-zinc-400">
                  {r.rule_type} · Multiplier ×{r.multiplier} · Bounds {formatINR(r.min_price)}–{formatINR(r.max_price)}
                </p>
              </div>
              <button
                type="button"
                onClick={() => handleToggleRule(r)}
                className={`rounded-lg px-3 py-1 font-bold ${
                  r.is_active ? "bg-emerald-500/20 text-emerald-400" : "bg-zinc-800 text-zinc-400"
                }`}
              >
                {r.is_active ? "Active" : "Paused"}
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Scheduled Shows */}
      <div className="overflow-x-auto rounded-2xl border border-white/10 bg-[#14141C]">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-white/10 text-zinc-400">
              <th className="p-4">Movie</th>
              <th className="p-4">Theatre & Screen</th>
              <th className="p-4">Showtime</th>
              <th className="p-4">Base Price</th>
              <th className="p-4">Availability</th>
              <th className="p-4 text-right">Override</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {shows.slice(0, 20).map((s) => (
              <tr key={s.id} className="hover:bg-white/[0.02]">
                <td className="p-4 font-bold text-white">{s.movie_title}</td>
                <td className="p-4 text-zinc-300">
                  {s.theatre_name} · {s.screen_name}
                </td>
                <td className="p-4 text-zinc-300">{formatShowDateTime(s.start_time).full}</td>
                <td className="p-4 font-semibold text-white">{formatINR(s.base_price)}</td>
                <td className="p-4 text-emerald-400">
                  {s.available_seats}/{s.total_seats}
                </td>
                <td className="p-4 text-right">
                  <button
                    type="button"
                    onClick={() => setOverrideShowId(s.id)}
                    className="rounded-lg border border-white/15 px-2.5 py-1 text-[11px] font-semibold text-zinc-200 hover:border-[#E50914]"
                  >
                    Override Price
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={showModal} onClose={() => setShowModal(false)} title="Schedule New Show">
        <form onSubmit={handleScheduleShow} className="space-y-4">
          <select
            value={movieId}
            onChange={(e) => setMovieId(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          >
            {movies.map((m) => (
              <option key={m.id} value={m.id}>
                {m.title}
              </option>
            ))}
          </select>
          <select
            value={screenId}
            onChange={(e) => setScreenId(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          >
            {theatres.flatMap((t) =>
              t.screens.map((sc) => (
                <option key={sc.id} value={sc.id}>
                  {t.name} — {sc.name} ({sc.screen_type})
                </option>
              ))
            )}
          </select>
          <input
            type="datetime-local"
            required
            value={startTime}
            onChange={(e) => setStartTime(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          />
          <input
            type="number"
            required
            value={basePrice}
            onChange={(e) => setBasePrice(e.target.value)}
            placeholder="Base Price (INR)"
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          />
          <button type="submit" className="w-full rounded-xl bg-[#E50914] py-2.5 text-sm font-bold text-white">
            Schedule Show
          </button>
        </form>
      </Modal>

      <Modal open={overrideShowId !== null} onClose={() => setOverrideShowId(null)} title={`Override Show #${overrideShowId} Price`}>
        <form onSubmit={handleSaveOverride} className="space-y-4">
          <select
            value={overrideCategory}
            onChange={(e) => setOverrideCategory(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          >
            <option value="1">Standard</option>
            <option value="2">Premium</option>
            <option value="3">Recliner VIP</option>
          </select>
          <input
            type="number"
            placeholder="Manual Override Price (leave empty to clear)"
            value={overridePrice}
            onChange={(e) => setOverridePrice(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          />
          <button type="submit" className="w-full rounded-xl bg-[#E50914] py-2.5 text-sm font-bold text-white">
            Apply Override
          </button>
        </form>
      </Modal>
    </div>
  );
}
