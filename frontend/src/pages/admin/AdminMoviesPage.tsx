import React, { useEffect, useState } from "react";
import { Plus, RefreshCw, Trash2 } from "lucide-react";
import { api, getApiErrorMessage } from "../../api/client";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../hooks/useToast";
import type { Movie } from "../../types";

export function AdminMoviesPage() {
  const { showToast } = useToast();
  const [movies, setMovies] = useState<Movie[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);

  const [title, setTitle] = useState("");
  const [synopsis, setSynopsis] = useState("");
  const [runtime, setRuntime] = useState(140);
  const [language, setLanguage] = useState("English");
  const [releaseDate, setReleaseDate] = useState("2026-12-20");
  const [statusVal, setStatusVal] = useState<"NOW_SHOWING" | "UPCOMING">("NOW_SHOWING");

  const load = () => {
    setLoading(true);
    api
      .get<{ results: Movie[] }>("/movies/admin/")
      .then((res) => setMovies(res.data.results || []))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleTMDBSync = async () => {
    setSyncing(true);
    try {
      const res = await api.post("/movies/admin/tmdb-sync/", { category: "now_playing", limit: 6 });
      showToast(`Synced ${res.data.synced_count} movies from TMDB!`, "success");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err, "TMDB sync requires TMDB_API_KEY in .env"), "error");
    } finally {
      setSyncing(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/movies/admin/", {
        title,
        synopsis,
        runtime_mins: runtime,
        language,
        release_date: releaseDate,
        status: statusVal,
      });
      showToast("Movie added to catalogue.", "success");
      setCreateOpen(false);
      setTitle("");
      setSynopsis("");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleDelete = async (m: Movie) => {
    if (!window.confirm(`Delete movie "${m.title}"?`)) return;
    try {
      await api.delete(`/movies/admin/${m.id}/`);
      showToast("Movie deleted.", "info");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Cannot delete movie with active shows."), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-white">Movies & TMDB Sync</h1>
          <p className="text-sm text-zinc-400">Manage local movie catalogue and import metadata from TMDB</p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={handleTMDBSync}
            disabled={syncing}
            className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-[#14141C] px-4 py-2 text-xs font-semibold text-zinc-200 hover:border-white/30"
          >
            <RefreshCw className={`h-4 w-4 ${syncing ? "animate-spin" : ""}`} />
            {syncing ? "Syncing..." : "Sync TMDB"}
          </button>
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="inline-flex items-center gap-2 rounded-xl bg-[#E50914] px-4 py-2 text-xs font-bold text-white shadow-glow hover:bg-[#FF2E38]"
          >
            <Plus className="h-4 w-4" /> Add Movie
          </button>
        </div>
      </div>

      <div className="overflow-x-auto rounded-2xl border border-white/10 bg-[#14141C]">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-white/10 text-zinc-400">
              <th className="p-4">Movie</th>
              <th className="p-4">Language</th>
              <th className="p-4">Runtime</th>
              <th className="p-4">Rating</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {loading ? (
              <tr>
                <td colSpan={6} className="p-6 text-center text-zinc-500">
                  Loading movies...
                </td>
              </tr>
            ) : (
              movies.map((m) => (
                <tr key={m.id} className="hover:bg-white/[0.02]">
                  <td className="p-4 font-bold text-white">{m.title}</td>
                  <td className="p-4 text-zinc-300">{m.language}</td>
                  <td className="p-4 text-zinc-300">{m.runtime_mins}m</td>
                  <td className="p-4 font-semibold text-amber-400">{m.rating_avg}</td>
                  <td className="p-4">
                    <span className="rounded-full bg-white/10 px-2.5 py-0.5 text-[10px] font-bold text-zinc-200">
                      {m.status}
                    </span>
                  </td>
                  <td className="p-4 text-right">
                    <button
                      type="button"
                      onClick={() => handleDelete(m)}
                      aria-label={`Delete ${m.title}`}
                      className="rounded-lg p-1.5 text-red-400 hover:bg-red-500/10"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Add New Movie">
        <form onSubmit={handleCreate} className="space-y-4">
          <input
            required
            placeholder="Movie Title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          />
          <textarea
            required
            rows={3}
            placeholder="Synopsis"
            value={synopsis}
            onChange={(e) => setSynopsis(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              type="number"
              required
              value={runtime}
              onChange={(e) => setRuntime(Number(e.target.value))}
              placeholder="Runtime (mins)"
              className="rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
            />
            <input
              required
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              placeholder="Language"
              className="rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <input
              type="date"
              required
              value={releaseDate}
              onChange={(e) => setReleaseDate(e.target.value)}
              className="rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
            />
            <select
              value={statusVal}
              onChange={(e) => setStatusVal(e.target.value as "NOW_SHOWING" | "UPCOMING")}
              className="rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
            >
              <option value="NOW_SHOWING">NOW_SHOWING</option>
              <option value="UPCOMING">UPCOMING</option>
            </select>
          </div>
          <button
            type="submit"
            className="w-full rounded-xl bg-[#E50914] py-2.5 text-sm font-bold text-white"
          >
            Save Movie
          </button>
        </form>
      </Modal>
    </div>
  );
}
