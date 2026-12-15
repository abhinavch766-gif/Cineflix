import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, CreditCard, ShieldCheck, Smartphone, Wallet } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import { api, getApiErrorMessage } from "../../api/client";
import { useToast } from "../../hooks/useToast";
import type { Booking } from "../../types";
import { formatINR, formatShowDateTime } from "../../utils/format";

export function CheckoutPage() {
  const { bookingId } = useParams<{ bookingId: string }>();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [booking, setBooking] = useState<Booking | null>(null);
  const [loading, setLoading] = useState(true);
  const [method, setMethod] = useState<"UPI" | "CARD" | "WALLET">("UPI");
  const [upiId, setUpiId] = useState("aarav@okcineflix");
  const [cardLast4, setCardLast4] = useState("4242");
  const [walletName, setWalletName] = useState("CinePay Wallet");
  const [simulateOutcome, setSimulateOutcome] = useState<
    "SUCCESS" | "INSUFFICIENT_FUNDS" | "GATEWAY_TIMEOUT" | "BANK_DECLINED"
  >("SUCCESS");
  const [paying, setPaying] = useState(false);
  const [lastError, setLastError] = useState<string | null>(null);

  useEffect(() => {
    if (!bookingId) return;
    api
      .get<Booking>(`/bookings/${bookingId}/`)
      .then((res) => setBooking(res.data))
      .catch((err) => showToast(getApiErrorMessage(err, "Booking not found."), "error"))
      .finally(() => setLoading(false));
  }, [bookingId]);

  const handlePay = async () => {
    if (!booking) return;
    setPaying(true);
    setLastError(null);
    const idempotencyKey = `pay-${booking.id}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    try {
      const res = await api.post("/payments/checkout/", {
        booking_id: booking.id,
        method,
        idempotency_key: idempotencyKey,
        simulate_outcome: simulateOutcome,
        upi_id: upiId,
        card_last4: cardLast4,
        wallet_name: walletName,
      });
      showToast(`Booking ${res.data.booking.booking_code} confirmed!`, "success");
      navigate(`/my-bookings?confirmed=${res.data.booking.booking_code}`);
    } catch (err: unknown) {
      const msg = getApiErrorMessage(err, "Payment failed.");
      setLastError(msg);
      showToast(msg, "error");
    } finally {
      setPaying(false);
    }
  };

  if (loading || !booking) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-12">
        <div className="h-96 animate-pulse rounded-3xl bg-[#14141C]" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="font-display text-3xl font-extrabold text-white">Simulated Checkout</h1>
          <p className="mt-1 text-sm text-zinc-400">
            Booking Ref: <span className="font-mono text-zinc-200">{booking.booking_code}</span>
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-1.5 text-xs font-semibold text-emerald-400">
          <ShieldCheck className="h-4 w-4" />
          Safe Sandbox Payment Gateway
        </span>
      </div>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-5">
        {/* Payment Simulator */}
        <div className="space-y-6 rounded-3xl border border-white/10 bg-[#14141C] p-6 lg:col-span-3">
          <h2 className="font-display text-lg font-bold text-white">Choose Payment Method</h2>

          <div className="grid grid-cols-3 gap-3">
            {[
              { id: "UPI", label: "UPI", icon: Smartphone },
              { id: "CARD", label: "Card", icon: CreditCard },
              { id: "WALLET", label: "Wallet", icon: Wallet },
            ].map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                type="button"
                onClick={() => setMethod(id as "UPI" | "CARD" | "WALLET")}
                className={`flex flex-col items-center gap-2 rounded-2xl border p-4 text-sm font-semibold transition ${
                  method === id
                    ? "border-[#E50914] bg-[#E50914]/15 text-white shadow-glow"
                    : "border-white/10 bg-[#0A0A0F] text-zinc-400 hover:border-white/25"
                }`}
              >
                <Icon className="h-5 w-5" />
                {label}
              </button>
            ))}
          </div>

          {method === "UPI" && (
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
                Simulated UPI VPA (No real bank link)
              </label>
              <input
                type="text"
                value={upiId}
                onChange={(e) => setUpiId(e.target.value)}
                className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-4 py-2.5 text-sm text-white focus:border-[#E50914] focus:outline-none"
              />
            </div>
          )}

          {method === "CARD" && (
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
                Simulated Card Last 4 Digits (Never enter real card info)
              </label>
              <select
                value={cardLast4}
                onChange={(e) => setCardLast4(e.target.value)}
                className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-4 py-2.5 text-sm text-white focus:border-[#E50914] focus:outline-none"
              >
                <option value="4242">Visa Test •••• 4242</option>
                <option value="5555">Mastercard Test •••• 5555</option>
                <option value="6011">RuPay Test •••• 6011</option>
              </select>
            </div>
          )}

          {method === "WALLET" && (
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
                Simulated Digital Wallet
              </label>
              <select
                value={walletName}
                onChange={(e) => setWalletName(e.target.value)}
                className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-4 py-2.5 text-sm text-white focus:border-[#E50914] focus:outline-none"
              >
                <option value="CinePay Wallet">CinePay Wallet (Simulated)</option>
                <option value="DemoPay Wallet">DemoPay Wallet (Simulated)</option>
              </select>
            </div>
          )}

          {/* Simulated Outcome Switcher for Demo/Testing */}
          <div className="rounded-2xl border border-amber-500/25 bg-amber-500/5 p-4">
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider text-amber-300">
              Gateway Simulation Mode (Testing & Demo)
            </label>
            <select
              value={simulateOutcome}
              onChange={(e) => setSimulateOutcome(e.target.value as typeof simulateOutcome)}
              className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] px-3 py-2 text-sm text-white focus:border-amber-400 focus:outline-none"
            >
              <option value="SUCCESS">✓ Simulate Successful Payment</option>
              <option value="INSUFFICIENT_FUNDS">✕ Simulate Insufficient Funds (Retryable Failure)</option>
              <option value="GATEWAY_TIMEOUT">✕ Simulate Gateway Timeout (Retryable Failure)</option>
              <option value="BANK_DECLINED">✕ Simulate Issuing Bank Decline</option>
            </select>
          </div>

          {lastError && (
            <div className="flex items-start gap-2.5 rounded-2xl border border-red-500/40 bg-red-500/10 p-4 text-sm text-red-300">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <div>
                <p className="font-semibold">Payment Attempt Declined</p>
                <p className="text-xs opacity-90">{lastError} Your seats remain held until expiry—switch to Success and retry.</p>
              </div>
            </div>
          )}

          <button
            type="button"
            disabled={paying || booking.status === "CONFIRMED"}
            onClick={handlePay}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#E50914] py-3.5 text-sm font-bold text-white shadow-glow transition hover:bg-[#FF2E38] disabled:opacity-50"
          >
            <CheckCircle2 className="h-4 w-4" />
            {paying ? "Processing Simulated Payment..." : `Pay ${formatINR(booking.total_amount)}`}
          </button>
        </div>

        {/* Order Summary */}
        <div className="h-fit space-y-4 rounded-3xl border border-white/10 bg-[#14141C] p-6 lg:col-span-2">
          <h2 className="font-display text-lg font-bold text-white">Order Summary</h2>
          <div className="border-b border-white/10 pb-4">
            <p className="font-bold text-white">{booking.movie_title}</p>
            <p className="mt-0.5 text-xs text-zinc-400">
              {booking.theatre_name} • {booking.screen_name}
            </p>
            <p className="mt-0.5 text-xs text-zinc-400">
              {formatShowDateTime(booking.show_start_time).full}
            </p>
            <div className="mt-2.5 flex flex-wrap gap-1.5">
              {booking.seats.map((s) => (
                <span key={s.id} className="rounded bg-white/10 px-2 py-0.5 text-xs font-semibold text-zinc-200">
                  {s.row_label}
                  {s.seat_number}
                </span>
              ))}
            </div>
          </div>

          <div className="space-y-2 text-sm">
            <div className="flex justify-between text-zinc-300">
              <span>Tickets ({booking.seats.length})</span>
              <span>{formatINR(booking.ticket_subtotal)}</span>
            </div>
            {parseFloat(booking.food_subtotal) > 0 && (
              <div className="flex justify-between text-zinc-300">
                <span>Food & Beverage</span>
                <span>{formatINR(booking.food_subtotal)}</span>
              </div>
            )}
            <div className="flex justify-between text-zinc-400">
              <span>Convenience Fee</span>
              <span>{formatINR(booking.convenience_fee)}</span>
            </div>
            <div className="flex justify-between text-zinc-400">
              <span>GST (18%)</span>
              <span>{formatINR(booking.tax_amount)}</span>
            </div>
            <div className="flex justify-between border-t border-white/10 pt-3 text-base font-extrabold text-white">
              <span>Total Payable</span>
              <span className="text-[#FF2E38]">{formatINR(booking.total_amount)}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
