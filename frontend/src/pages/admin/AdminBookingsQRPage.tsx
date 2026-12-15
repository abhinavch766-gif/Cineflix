import React, { useEffect, useState } from "react";
import { CheckCircle2, QrCode, XCircle } from "lucide-react";
import { api, getApiErrorMessage } from "../../api/client";
import { useToast } from "../../hooks/useToast";
import type { Booking } from "../../types";
import { formatINR, formatShowDateTime } from "../../utils/format";

export function AdminBookingsQRPage() {
  const { showToast } = useToast();
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [qrPayload, setQrPayload] = useState("");
  const [qrSig, setQrSig] = useState("");
  const [verifyResult, setVerifyResult] = useState<{
    valid: boolean;
    booking_code?: string;
    movie_title?: string;
    seats?: string[];
    customer_name?: string;
    already_checked_in?: boolean;
  } | null>(null);

  const load = () => {
    api.get<{ results: Booking[] }>("/bookings/admin/").then((res) => setBookings(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.post("/bookings/verify-qr/", {
        qr_payload: qrPayload,
        qr_signature: qrSig,
        mark_checked_in: true,
      });
      setVerifyResult(res.data);
      showToast("Ticket QR verified and checked in!", "success");
      load();
    } catch (err) {
      setVerifyResult({ valid: false });
      showToast(getApiErrorMessage(err, "Invalid QR ticket."), "error");
    }
  };

  const handleCancelOverride = async (b: Booking) => {
    try {
      await api.post(`/bookings/${b.id}/cancel/`, { reason: "Admin cancellation override" });
      showToast(`Cancelled ${b.booking_code}`, "info");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-display text-2xl font-extrabold text-white">Bookings & Gate QR Verifier</h1>
        <p className="text-sm text-zinc-400">Inspect customer bookings and verify cryptographic HMAC-SHA256 e-tickets</p>
      </div>

      {/* QR Gate Scanner Simulator */}
      <form onSubmit={handleVerify} className="rounded-2xl border border-white/10 bg-[#14141C] p-5 space-y-4">
        <h2 className="flex items-center gap-2 font-display text-base font-bold text-white">
          <QrCode className="h-4 w-4 text-[#E50914]" /> Gate QR Ticket Verification
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <input
            required
            placeholder="Paste QR JSON Payload..."
            value={qrPayload}
            onChange={(e) => setQrPayload(e.target.value)}
            className="rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2 text-xs font-mono text-white"
          />
          <input
            required
            placeholder="Paste HMAC-SHA256 Signature..."
            value={qrSig}
            onChange={(e) => setQrSig(e.target.value)}
            className="rounded-xl border border-white/10 bg-[#0A0A0F] px-3.5 py-2 text-xs font-mono text-white"
          />
        </div>
        <button type="submit" className="rounded-xl bg-[#E50914] px-5 py-2 text-xs font-bold text-white">
          Verify & Check In
        </button>

        {verifyResult && (
          <div
            className={`flex items-center gap-3 rounded-xl p-3 text-xs ${
              verifyResult.valid ? "bg-emerald-500/15 text-emerald-300" : "bg-red-500/15 text-red-300"
            }`}
          >
            {verifyResult.valid ? (
              <>
                <CheckCircle2 className="h-4 w-4 shrink-0" />
                <span>
                  VALID TICKET: <strong>{verifyResult.booking_code}</strong> • {verifyResult.customer_name} •{" "}
                  {verifyResult.movie_title} • Seats: {verifyResult.seats?.join(", ")}
                </span>
              </>
            ) : (
              <>
                <XCircle className="h-4 w-4 shrink-0" />
                <span>Ticket signature verification failed.</span>
              </>
            )}
          </div>
        )}
      </form>

      <div className="overflow-x-auto rounded-2xl border border-white/10 bg-[#14141C]">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-white/10 text-zinc-400">
              <th className="p-4">Booking Code</th>
              <th className="p-4">Customer</th>
              <th className="p-4">Movie & Show</th>
              <th className="p-4">Total</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {bookings.map((b) => (
              <tr key={b.id} className="hover:bg-white/[0.02]">
                <td className="p-4 font-mono font-bold text-white">{b.booking_code}</td>
                <td className="p-4 text-zinc-300">{b.customer_email}</td>
                <td className="p-4 text-zinc-300">
                  {b.movie_title}
                  <span className="block text-[10px] text-zinc-500">
                    {formatShowDateTime(b.show_start_time).full}
                  </span>
                </td>
                <td className="p-4 font-bold text-white">{formatINR(b.total_amount)}</td>
                <td className="p-4">
                  <span className="rounded-full bg-white/10 px-2.5 py-0.5 text-[10px] font-bold text-zinc-200">
                    {b.status}
                  </span>
                </td>
                <td className="p-4 text-right space-x-2">
                  {b.qr_payload && (
                    <button
                      type="button"
                      onClick={() => {
                        setQrPayload(b.qr_payload);
                        setQrSig(b.qr_signature);
                      }}
                      className="rounded-lg border border-white/15 px-2.5 py-1 text-[10px] font-semibold text-zinc-200 hover:border-white/30"
                    >
                      Load QR
                    </button>
                  )}
                  {b.status === "CONFIRMED" && (
                    <button
                      type="button"
                      onClick={() => handleCancelOverride(b)}
                      className="rounded-lg border border-red-500/35 px-2.5 py-1 text-[10px] font-semibold text-red-400 hover:bg-red-500/10"
                    >
                      Cancel
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
