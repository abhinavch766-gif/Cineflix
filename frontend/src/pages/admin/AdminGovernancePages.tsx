import React, { useEffect, useState } from "react";
import { api, getApiErrorMessage } from "../../api/client";
import { useToast } from "../../hooks/useToast";
import type { ReviewItem } from "../../types";

export function AdminReviewsPage() {
  const { showToast } = useToast();
  const [reviews, setReviews] = useState<Array<ReviewItem & { user_email: string }>>([]);

  const load = () => {
    api.get("/reviews/admin/").then((res) => setReviews(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const handleModerate = async (id: number, moderation_status: string) => {
    try {
      await api.patch(`/reviews/admin/${id}/moderate/`, { moderation_status });
      showToast(`Review set to ${moderation_status}.`, "info");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="font-display text-2xl font-extrabold text-white">Review Moderation</h1>
      <div className="space-y-3">
        {reviews.map((r) => (
          <div key={r.id} className="flex flex-col justify-between gap-4 rounded-2xl border border-white/10 bg-[#14141C] p-5 sm:flex-row sm:items-center">
            <div>
              <p className="text-sm font-bold text-white">
                {r.movie_title} · {r.rating}/10
              </p>
              <p className="text-xs text-zinc-400">
                {r.user_name} ({r.user_email}) • Status: <strong>{r.moderation_status}</strong>
              </p>
              <p className="mt-2 text-sm text-zinc-200">{r.comment}</p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => handleModerate(r.id, "APPROVED")}
                className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-bold text-white"
              >
                Approve
              </button>
              <button
                type="button"
                onClick={() => handleModerate(r.id, "HIDDEN")}
                className="rounded-lg bg-red-600/80 px-3 py-1.5 text-xs font-bold text-white"
              >
                Hide
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function AdminNotificationsPage() {
  const { showToast } = useToast();
  const [title, setTitle] = useState("");
  const [message, setMessage] = useState("");
  const [sendSms, setSendSms] = useState(true);
  const [logs, setLogs] = useState<Array<{ id: number; recipient: string; channel: string; status: string; provider_response: string; sent_at: string }>>([]);

  const load = () => {
    api.get("/notifications/admin/").then((res) => setLogs(res.data || []));
  };

  useEffect(() => {
    load();
  }, []);

  const handleBroadcast = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.post("/notifications/admin/", {
        title,
        message,
        send_email: true,
        send_sms: sendSms,
      });
      showToast(`Broadcast sent to ${res.data.dispatched_count} customers!`, "success");
      setTitle("");
      setMessage("");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-8">
      <h1 className="font-display text-2xl font-extrabold text-white">Notifications & Broadcasts</h1>
      <form onSubmit={handleBroadcast} className="space-y-4 rounded-2xl border border-white/10 bg-[#14141C] p-6">
        <h2 className="font-display text-base font-bold text-white">Broadcast Announcement to All Customers</h2>
        <input
          required
          placeholder="Title (e.g. Weekend IMAX Festival Offer)"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
        />
        <textarea
          required
          rows={3}
          placeholder="Announcement message..."
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
        />
        <label className="flex items-center gap-2 text-xs text-zinc-300">
          <input type="checkbox" checked={sendSms} onChange={(e) => setSendSms(e.target.checked)} />
          Include Simulated SMS Log Dispatch
        </label>
        <button type="submit" className="rounded-xl bg-[#E50914] px-5 py-2.5 text-xs font-bold text-white">
          Send Broadcast
        </button>
      </form>

      <div className="overflow-x-auto rounded-2xl border border-white/10 bg-[#14141C]">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-white/10 text-zinc-400">
              <th className="p-4">Recipient</th>
              <th className="p-4">Channel</th>
              <th className="p-4">Status</th>
              <th className="p-4">Provider Response</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {logs.map((l) => (
              <tr key={l.id}>
                <td className="p-4 text-white">{l.recipient}</td>
                <td className="p-4 text-zinc-300">{l.channel}</td>
                <td className="p-4 text-emerald-400">{l.status}</td>
                <td className="p-4 text-zinc-400">{l.provider_response}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function AdminAuditLogsPage() {
  const [logs, setLogs] = useState<
    Array<{
      id: number;
      actor_email: string | null;
      action: string;
      entity_type: string;
      entity_id: string;
      after_state: Record<string, unknown>;
      created_at: string;
    }>
  >([]);

  useEffect(() => {
    api.get("/analytics/admin/audit-logs/").then((res) => setLogs(res.data.results || []));
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="font-display text-2xl font-extrabold text-white">Administrative Audit Logs</h1>
      <div className="overflow-x-auto rounded-2xl border border-white/10 bg-[#14141C]">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-white/10 text-zinc-400">
              <th className="p-4">Timestamp</th>
              <th className="p-4">Actor</th>
              <th className="p-4">Action</th>
              <th className="p-4">Entity</th>
              <th className="p-4">After State</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {logs.map((l) => (
              <tr key={l.id}>
                <td className="p-4 text-zinc-400">{new Date(l.created_at).toLocaleString()}</td>
                <td className="p-4 text-white">{l.actor_email || "System"}</td>
                <td className="p-4 font-bold text-[#FF4D57]">{l.action}</td>
                <td className="p-4 text-zinc-300">
                  {l.entity_type}#{l.entity_id}
                </td>
                <td className="p-4 font-mono text-[11px] text-zinc-400">{JSON.stringify(l.after_state)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
