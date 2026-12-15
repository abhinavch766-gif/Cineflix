import React, { useEffect, useState } from "react";
import { Award, Save, User as UserIcon } from "lucide-react";
import { api, getApiErrorMessage } from "../../api/client";
import { useAuth } from "../../hooks/useAuth";
import { useCity } from "../../hooks/useCity";
import { useToast } from "../../hooks/useToast";
import { formatINR } from "../../utils/format";

interface PaymentRecord {
  id: number;
  booking_code: string;
  method: string;
  amount: string;
  status: string;
  gateway_ref: string;
  masked_instrument: string;
  created_at: string;
}

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const { cities } = useCity();
  const { showToast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [phone, setPhone] = useState(user?.profile.phone || "");
  const [preferredCity, setPreferredCity] = useState<string>(
    user?.profile.preferred_city ? String(user.profile.preferred_city) : ""
  );
  const [saving, setSaving] = useState(false);
  const [payments, setPayments] = useState<PaymentRecord[]>([]);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setPhone(user.profile.phone || "");
      setPreferredCity(user.profile.preferred_city ? String(user.profile.preferred_city) : "");
    }
    api
      .get<{ results?: PaymentRecord[] } | PaymentRecord[]>("/payments/my-transactions/")
      .then((res) => {
        setPayments(Array.isArray(res.data) ? res.data : res.data.results || []);
      })
      .catch(() => {});
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.patch("/auth/me/", {
        full_name: fullName,
        phone,
        preferred_city: preferredCity ? Number(preferredCity) : null,
      });
      await refreshUser();
      showToast("Profile updated.", "success");
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8 space-y-8">
      <div className="flex flex-col justify-between gap-4 rounded-3xl border border-white/10 bg-[#14141C] p-6 sm:flex-row sm:items-center">
        <div className="flex items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#E50914]/20 text-[#E50914]">
            <UserIcon className="h-7 w-7" />
          </div>
          <div>
            <h1 className="font-display text-2xl font-extrabold text-white">{user?.full_name}</h1>
            <p className="text-sm text-zinc-400">{user?.email} • Role: {user?.role}</p>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded-2xl border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-amber-300">
          <Award className="h-5 w-5" />
          <div>
            <p className="text-[11px] uppercase tracking-wider">Loyalty Points</p>
            <p className="font-display text-lg font-extrabold">{user?.profile.loyalty_points ?? 0} pts</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <form onSubmit={handleSave} className="space-y-4 rounded-3xl border border-white/10 bg-[#14141C] p-6">
          <h2 className="font-display text-lg font-bold text-white">Account Settings</h2>
          <div>
            <label className="mb-1 block text-xs font-semibold text-zinc-400">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-zinc-400">Phone</label>
            <input
              type="text"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-zinc-400">Preferred City</label>
            <select
              value={preferredCity}
              onChange={(e) => setPreferredCity(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2.5 text-sm text-white"
            >
              <option value="">None</option>
              {cities.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl bg-[#E50914] px-5 py-2.5 text-sm font-bold text-white hover:bg-[#FF2E38]"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Profile"}
          </button>
        </form>

        <div className="rounded-3xl border border-white/10 bg-[#14141C] p-6">
          <h2 className="mb-4 font-display text-lg font-bold text-white">Payment Transactions</h2>
          <div className="max-h-72 space-y-2.5 overflow-y-auto">
            {payments.length === 0 ? (
              <p className="text-sm text-zinc-500">No payment records yet.</p>
            ) : (
              payments.map((p) => (
                <div key={p.id} className="flex items-center justify-between rounded-xl bg-[#0A0A0F] p-3 text-xs">
                  <div>
                    <p className="font-bold text-white">
                      {p.booking_code} · {p.method}
                    </p>
                    <p className="text-zinc-500">
                      {p.gateway_ref} • {p.masked_instrument}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="font-bold text-white">{formatINR(p.amount)}</p>
                    <span
                      className={`text-[10px] font-bold ${
                        p.status === "SUCCESS"
                          ? "text-emerald-400"
                          : p.status === "REFUNDED"
                          ? "text-sky-400"
                          : "text-red-400"
                      }`}
                    >
                      {p.status}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
