import { useEffect, useState } from "react";
import { Download, QrCode, RefreshCw, Ticket, XCircle } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { api, getApiErrorMessage } from "../../api/client";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../hooks/useToast";
import type { Booking } from "../../types";
import { FALLBACK_POSTER, formatINR, formatShowDateTime } from "../../utils/format";

export function MyBookingsPage() {
  const [searchParams] = useSearchParams();
  const confirmedCode = searchParams.get("confirmed");
  const { showToast } = useToast();

  const [bookings, setBookings] = useState<Booking[]>([]);
  const [loading, setLoading] = useState(true);
  const [qrModalOpen, setQrModalOpen] = useState(false);
  const [qrData, setQrData] = useState<{
    booking_code: string;
    qr_image_data_url: string;
    qr_payload: string;
    qr_signature: string;
  } | null>(null);

  const loadBookings = () => {
    setLoading(true);
    api
      .get<Booking[]>("/bookings/")
      .then((res) => setBookings(res.data || []))
      .catch(() => setBookings([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadBookings();
  }, []);

  const handleOpenQR = async (bookingId: number) => {
    try {
      const res = await api.get(`/bookings/${bookingId}/qr/`);
      setQrData(res.data);
      setQrModalOpen(true);
    } catch (err) {
      showToast(getApiErrorMessage(err, "Could not load QR ticket."), "error");
    }
  };

  const handleDownloadPDF = async (booking: Booking) => {
    try {
      const res = await api.get(`/bookings/${booking.id}/pdf/`, { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `CINEFLIX-${booking.booking_code}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      showToast(getApiErrorMessage(err, "Failed to download PDF."), "error");
    }
  };

  const handleCancel = async (booking: Booking) => {
    if (!window.confirm(`Cancel booking ${booking.booking_code}? Eligible refunds are initiated automatically.`)) {
      return;
    }
    try {
      await api.post(`/bookings/${booking.id}/cancel/`, { reason: "Cancelled by customer" });
      showToast(`Booking ${booking.booking_code} cancelled & seats released.`, "info");
      loadBookings();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Cancellation failed."), "error");
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="font-display text-3xl font-extrabold text-white">My Bookings & E-Tickets</h1>
          <p className="mt-1 text-sm text-zinc-400">
            Access verifiable QR codes, downloadable PDF invoices, and manage cancellations
          </p>
        </div>
        <button
          type="button"
          onClick={loadBookings}
          className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-[#14141C] px-3.5 py-2 text-xs font-semibold text-zinc-200 hover:border-white/25"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      {confirmedCode && (
        <div className="mb-6 rounded-2xl border border-emerald-500/40 bg-emerald-500/10 p-4 text-sm text-emerald-300">
          🎉 Booking <span className="font-mono font-bold">{confirmedCode}</span> is confirmed! Your QR e-ticket and PDF invoice are ready below.
        </div>
      )}

      {loading ? (
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-40 animate-pulse rounded-2xl bg-[#14141C]" />
          ))}
        </div>
      ) : bookings.length === 0 ? (
        <div className="rounded-3xl border border-white/10 bg-[#14141C] p-12 text-center">
          <Ticket className="mx-auto h-10 w-10 text-zinc-600" />
          <p className="mt-3 text-lg font-bold text-white">No bookings yet</p>
          <p className="mt-1 text-sm text-zinc-400">Discover what's playing and lock your seats.</p>
          <Link
            to="/explore"
            className="mt-5 inline-block rounded-xl bg-[#E50914] px-5 py-2.5 text-sm font-bold text-white"
          >
            Browse Movies
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {bookings.map((b) => {
            const statusColor =
              b.status === "CONFIRMED"
                ? "bg-emerald-500/15 text-emerald-400 border-emerald-500/30"
                : b.status === "CANCELLED"
                ? "bg-red-500/15 text-red-400 border-red-500/30"
                : "bg-amber-500/15 text-amber-300 border-amber-500/30";

            return (
              <div
                key={b.id}
                className="flex flex-col justify-between gap-5 rounded-2xl border border-white/10 bg-[#14141C] p-5 sm:flex-row sm:items-center"
              >
                <div className="flex gap-4">
                  <img
                    src={b.movie_poster || FALLBACK_POSTER}
                    alt={b.movie_title}
                    onError={(e) => {
                      (e.currentTarget as HTMLImageElement).src = FALLBACK_POSTER;
                    }}
                    className="h-28 w-20 shrink-0 rounded-xl object-cover"
                  />
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-zinc-400">{b.booking_code}</span>
                      <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${statusColor}`}>
                        {b.status}
                      </span>
                    </div>
                    <h2 className="font-display text-lg font-bold text-white">{b.movie_title}</h2>
                    <p className="text-xs text-zinc-400">
                      {b.theatre_name} ({b.city_name}) • {b.screen_name} ({b.show_format})
                    </p>
                    <p className="text-xs text-zinc-300">{formatShowDateTime(b.show_start_time).full}</p>
                    <p className="text-xs text-zinc-300">
                      Seats:{" "}
                      <span className="font-semibold text-white">
                        {b.seats.map((s) => `${s.row_label}${s.seat_number}`).join(", ")}
                      </span>
                    </p>
                  </div>
                </div>

                <div className="flex flex-col items-start gap-3 sm:items-end">
                  <p className="font-display text-xl font-extrabold text-white">
                    {formatINR(b.total_amount)}
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {b.status === "CONFIRMED" && (
                      <>
                        <button
                          type="button"
                          onClick={() => handleOpenQR(b.id)}
                          className="inline-flex items-center gap-1.5 rounded-xl bg-[#E50914] px-3.5 py-2 text-xs font-bold text-white hover:bg-[#FF2E38]"
                        >
                          <QrCode className="h-3.5 w-3.5" /> View QR
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDownloadPDF(b)}
                          className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3.5 py-2 text-xs font-semibold text-white hover:bg-white/10"
                        >
                          <Download className="h-3.5 w-3.5" /> PDF Ticket
                        </button>
                      </>
                    )}
                    {b.status === "PENDING" && (
                      <Link
                        to={`/checkout/${b.id}`}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-3.5 py-2 text-xs font-bold text-black"
                      >
                        Complete Payment
                      </Link>
                    )}
                    {(b.status === "CONFIRMED" || b.status === "PENDING") && (
                      <button
                        type="button"
                        onClick={() => handleCancel(b)}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-red-500/35 px-3 py-2 text-xs font-semibold text-red-400 hover:bg-red-500/10"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Cancel
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <Modal open={qrModalOpen} onClose={() => setQrModalOpen(false)} title="CINEFLIX Gate E-Ticket QR" maxWidthClass="max-w-md">
        {qrData && (
          <div className="space-y-4 text-center">
            <img
              src={qrData.qr_image_data_url}
              alt={`QR code for ${qrData.booking_code}`}
              className="mx-auto h-56 w-56 rounded-2xl bg-white p-3"
            />
            <p className="font-mono text-sm font-bold text-white">{qrData.booking_code}</p>
            <div className="rounded-xl bg-[#0A0A0F] p-3 text-left text-[11px] text-zinc-400">
              <p className="font-semibold text-zinc-300">Signed Payload (HMAC-SHA256):</p>
              <p className="mt-1 break-all font-mono">{qrData.qr_payload}</p>
              <p className="mt-2 font-semibold text-zinc-300">Signature:</p>
              <p className="mt-0.5 break-all font-mono text-emerald-400">{qrData.qr_signature}</p>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
