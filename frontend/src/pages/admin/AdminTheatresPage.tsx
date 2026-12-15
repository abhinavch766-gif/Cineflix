import React, { useEffect, useState } from "react";
import { Building2, Grid, Plus } from "lucide-react";
import { api, getApiErrorMessage } from "../../api/client";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../hooks/useToast";
import type { City, Theatre } from "../../types";

export function AdminTheatresPage() {
  const { showToast } = useToast();
  const [cities, setCities] = useState<City[]>([]);
  const [theatres, setTheatres] = useState<Theatre[]>([]);
  const [modalOpen, setModalOpen] = useState(false);

  const [cityId, setCityId] = useState("");
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");

  const load = () => {
    Promise.all([
      api.get<City[]>("/theatres/admin/cities/"),
      api.get<{ results: Theatre[] }>("/theatres/admin/"),
    ]).then(([cRes, tRes]) => {
      setCities(cRes.data || []);
      setTheatres(tRes.data.results || []);
      if (cRes.data?.length && !cityId) setCityId(String(cRes.data[0].id));
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreateTheatre = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/theatres/admin/", {
        city: Number(cityId),
        name,
        address,
        amenities: ["Dolby Atmos", "Recliners"],
      });
      showToast("Theatre created!", "success");
      setModalOpen(false);
      setName("");
      setAddress("");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleRegenerateSeats = async (screenId: number) => {
    try {
      const res = await api.post(`/seating/admin/screens/${screenId}/regenerate/`, {});
      showToast(`Regenerated ${res.data.seat_capacity} seats for screen #${screenId}.`, "success");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-white">Cities, Theatres & Screens</h1>
          <p className="text-sm text-zinc-400">{cities.length} active cities · {theatres.length} theatres</p>
        </div>
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-2 rounded-xl bg-[#E50914] px-4 py-2 text-xs font-bold text-white shadow-glow"
        >
          <Plus className="h-4 w-4" /> Add Theatre
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {theatres.map((t) => (
          <div key={t.id} className="rounded-2xl border border-white/10 bg-[#14141C] p-5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <h2 className="flex items-center gap-2 font-display text-base font-bold text-white">
                  <Building2 className="h-4 w-4 text-[#E50914]" /> {t.name}
                </h2>
                <p className="text-xs text-zinc-400">
                  {t.city_name} — {t.address}
                </p>
              </div>
            </div>
            <div className="space-y-2 border-t border-white/5 pt-3">
              {t.screens.map((sc) => (
                <div key={sc.id} className="flex items-center justify-between rounded-xl bg-[#0A0A0F] px-3 py-2 text-xs">
                  <span>
                    <strong className="text-white">{sc.name}</strong> ({sc.screen_type}) ·{" "}
                    <span className="text-zinc-400">{sc.seat_capacity} seats</span>
                  </span>
                  <button
                    type="button"
                    onClick={() => handleRegenerateSeats(sc.id)}
                    className="inline-flex items-center gap-1 text-[11px] font-semibold text-zinc-300 hover:text-[#E50914]"
                  >
                    <Grid className="h-3 w-3" /> Rebuild Grid
                  </button>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Create Theatre">
        <form onSubmit={handleCreateTheatre} className="space-y-4">
          <select
            value={cityId}
            onChange={(e) => setCityId(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          >
            {cities.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <input
            required
            placeholder="Theatre Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          />
          <textarea
            required
            rows={2}
            placeholder="Street Address"
            value={address}
            onChange={(e) => setAddress(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          />
          <button type="submit" className="w-full rounded-xl bg-[#E50914] py-2.5 text-sm font-bold text-white">
            Save Theatre
          </button>
        </form>
      </Modal>
    </div>
  );
}
