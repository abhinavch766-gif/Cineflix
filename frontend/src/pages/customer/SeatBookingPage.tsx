import { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  Accessibility,
  ArrowRight,
  Clock,
  Info,
  Lock,
  Minus,
  Plus,
  ShoppingBag,
  Sparkles,
  Unlock,
} from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import { api, getApiErrorMessage } from "../../api/client";
import { useAuth } from "../../hooks/useAuth";
import { useToast } from "../../hooks/useToast";
import type { FoodItem, SeatHold, SeatPricingTier, ShowSeat } from "../../types";
import { formatINR, formatShowDateTime } from "../../utils/format";

interface ShowSeatsResponse {
  show: {
    id: number;
    movie_id: number;
    movie_title: string;
    theatre_id: number;
    theatre_name: string;
    city_name: string;
    screen_name: string;
    screen_type: string;
    total_rows: number;
    total_cols: number;
    start_time: string;
    language: string;
    format: string;
  };
  pricing: SeatPricingTier[];
  seats: ShowSeat[];
  aisle_gaps: Array<{ row_label: string; grid_row: number; grid_col: number }>;
  my_active_hold: SeatHold | null;
}

export function SeatBookingPage() {
  const { showId } = useParams<{ showId: string }>();
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [data, setData] = useState<ShowSeatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [activeHold, setActiveHold] = useState<SeatHold | null>(null);
  const [secondsLeft, setSecondsLeft] = useState<number>(0);
  const [locking, setLocking] = useState(false);
  const [proceeding, setProceeding] = useState(false);

  const [foodItems, setFoodItems] = useState<FoodItem[]>([]);
  const [foodCart, setFoodCart] = useState<Record<number, number>>({});
  const [showBreakdown, setShowBreakdown] = useState(false);

  const fetchSeatMap = async () => {
    if (!showId) return;
    try {
      const res = await api.get<ShowSeatsResponse>(`/shows/${showId}/seats/`);
      setData(res.data);
      if (res.data.my_active_hold && res.data.my_active_hold.status === "ACTIVE") {
        setActiveHold(res.data.my_active_hold);
        setSelectedIds(res.data.my_active_hold.seat_ids);
        setSecondsLeft(res.data.my_active_hold.remaining_seconds);
      }
      // Load F&B catalogue for this theatre
      api
        .get<{ results?: FoodItem[] } | FoodItem[]>(`/food/items/?theatre=${res.data.show.theatre_id}`)
        .then((fRes) => {
          const items = Array.isArray(fRes.data) ? fRes.data : fRes.data.results || [];
          setFoodItems(items);
        })
        .catch(() => {});
    } catch (err) {
      showToast(getApiErrorMessage(err, "Could not load auditorium seat layout."), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSeatMap();
  }, [showId]);

  // 5-minute countdown timer
  useEffect(() => {
    if (!activeHold || secondsLeft <= 0) return;
    const timer = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          setActiveHold(null);
          setSelectedIds([]);
          showToast("Your 5-minute seat hold expired and was automatically released.", "info");
          fetchSeatMap();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [activeHold?.hold_token, secondsLeft > 0]);

  const rowsMap = useMemo(() => {
    if (!data) return [];
    const byRow = new Map<number, { rowLabel: string; nodes: Array<ShowSeat | { isAisle: true; col: number }> }>();
    for (const s of data.seats) {
      if (!byRow.has(s.grid_row)) {
        byRow.set(s.grid_row, { rowLabel: s.row_label, nodes: [] });
      }
      byRow.get(s.grid_row)!.nodes.push(s);
    }
    for (const gap of data.aisle_gaps) {
      if (byRow.has(gap.grid_row)) {
        byRow.get(gap.grid_row)!.nodes.push({ isAisle: true, col: gap.grid_col });
      }
    }
    const sortedRows = Array.from(byRow.entries())
      .sort((a, b) => a[0] - b[0])
      .map(([, val]) => {
        val.nodes.sort((a, b) => {
          const colA = "isAisle" in a ? a.col : a.grid_col;
          const colB = "isAisle" in b ? b.col : b.grid_col;
          return colA - colB;
        });
        return val;
      });
    return sortedRows;
  }, [data]);

  const selectedSeats = useMemo(() => {
    if (!data) return [];
    return data.seats.filter((s) => selectedIds.includes(s.id));
  }, [data, selectedIds]);

  const ticketTotal = useMemo(
    () => selectedSeats.reduce((acc, s) => acc + parseFloat(s.final_price), 0),
    [selectedSeats]
  );

  const foodTotal = useMemo(() => {
    return Object.entries(foodCart).reduce((sum, [fid, qty]) => {
      const item = foodItems.find((f) => f.id === Number(fid));
      return sum + (item ? parseFloat(item.price) * qty : 0);
    }, 0);
  }, [foodCart, foodItems]);

  const toggleSeat = (seat: ShowSeat) => {
    if (activeHold) {
      showToast("Release your active hold first to change seat selection.", "info");
      return;
    }
    const unavailable =
      seat.status === "BOOKED" ||
      seat.status === "BLOCKED" ||
      (seat.status === "HELD" && !seat.is_held_by_me);
    if (unavailable) return;

    setSelectedIds((prev) => {
      if (prev.includes(seat.id)) return prev.filter((id) => id !== seat.id);
      if (prev.length >= 10) {
        showToast("Maximum 10 seats allowed per booking.", "info");
        return prev;
      }
      return [...prev, seat.id];
    });
  };

  const handleLockSeats = async () => {
    if (!user) {
      navigate("/login", { state: { from: `/shows/${showId}/seats` } });
      return;
    }
    if (selectedIds.length === 0) return;
    setLocking(true);
    try {
      const res = await api.post<SeatHold>("/seating/holds/", {
        show_id: Number(showId),
        show_seat_ids: selectedIds,
      });
      setActiveHold(res.data);
      setSecondsLeft(res.data.remaining_seconds);
      showToast("Seats locked for 5 minutes! Add snacks or proceed to checkout.", "success");
      await fetchSeatMap();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Could not lock selected seats."), "error");
      await fetchSeatMap();
    } finally {
      setLocking(false);
    }
  };

  const handleReleaseHold = async () => {
    if (!activeHold) return;
    try {
      await api.delete(`/seating/holds/${activeHold.hold_token}/`);
      setActiveHold(null);
      setSecondsLeft(0);
      setSelectedIds([]);
      showToast("Seat hold released.", "info");
      await fetchSeatMap();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleProceedToCheckout = async () => {
    if (!activeHold) return;
    setProceeding(true);
    try {
      const foodPayload = Object.entries(foodCart)
        .filter(([, qty]) => qty > 0)
        .map(([food_item_id, quantity]) => ({ food_item_id: Number(food_item_id), quantity }));

      const idempotencyKey = `bk-${activeHold.hold_token}-${foodPayload.length}`;
      const res = await api.post<{ id: number }>("/bookings/", {
        hold_token: activeHold.hold_token,
        idempotency_key: idempotencyKey,
        food_items: foodPayload,
      });
      navigate(`/checkout/${res.data.id}`);
    } catch (err) {
      showToast(getApiErrorMessage(err, "Failed to initiate booking."), "error");
    } finally {
      setProceeding(false);
    }
  };

  const updateFoodQty = (item: FoodItem, delta: number) => {
    setFoodCart((prev) => {
      const curr = prev[item.id] || 0;
      const next = Math.max(0, Math.min(item.stock_qty, curr + delta));
      if (next === 0) {
        const copy = { ...prev };
        delete copy[item.id];
        return copy;
      }
      return { ...prev, [item.id]: next };
    });
  };

  if (loading || !data) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-12">
        <div className="h-[520px] animate-pulse rounded-3xl bg-[#14141C]" />
      </div>
    );
  }

  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const ss = String(secondsLeft % 60).padStart(2, "0");

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Header Bar */}
      <div className="mb-6 flex flex-col justify-between gap-4 rounded-2xl border border-white/10 bg-[#14141C] p-5 sm:flex-row sm:items-center">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-white">{data.show.movie_title}</h1>
          <p className="mt-0.5 text-sm text-zinc-400">
            {data.show.theatre_name} ({data.show.city_name}) • {data.show.screen_name} ({data.show.screen_type}) •{" "}
            {formatShowDateTime(data.show.start_time).full}
          </p>
        </div>

        {activeHold ? (
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 rounded-xl border border-amber-500/40 bg-amber-500/15 px-4 py-2 text-sm font-bold text-amber-300">
              <Clock className="h-4 w-4 animate-pulse" />
              Hold expires in {mm}:{ss}
            </div>
            <button
              type="button"
              onClick={handleReleaseHold}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 px-3 py-2 text-xs font-semibold text-zinc-300 hover:bg-white/5"
            >
              <Unlock className="h-3.5 w-3.5" /> Release
            </button>
          </div>
        ) : (
          <div className="text-xs text-zinc-400">
            Select up to <span className="font-bold text-white">10 seats</span> to lock for 5:00
          </div>
        )}
      </div>

      {/* Dynamic Pricing Legend */}
      <div className="mb-6 rounded-2xl border border-white/10 bg-[#14141C] p-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-4">
            {data.pricing.map((tier) => (
              <div key={tier.category_id} className="flex items-center gap-2 text-xs">
                <span
                  className="h-3.5 w-3.5 rounded-sm border"
                  style={{ borderColor: tier.color_hex, backgroundColor: `${tier.color_hex}33` }}
                />
                <span className="font-semibold text-white">{tier.display_name}</span>
                <span className="font-bold text-zinc-300">{formatINR(tier.final_price)}</span>
              </div>
            ))}
          </div>

          <button
            type="button"
            onClick={() => setShowBreakdown((v) => !v)}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-zinc-400 hover:text-white"
          >
            <Info className="h-3.5 w-3.5 text-[#E50914]" />
            {showBreakdown ? "Hide Dynamic Pricing Rules" : "View Dynamic Pricing Formula"}
          </button>
        </div>

        {showBreakdown && (
          <div className="mt-3 grid grid-cols-1 gap-3 border-t border-white/10 pt-3 sm:grid-cols-3">
            {data.pricing.map((tier) => (
              <div key={tier.category_id} className="rounded-xl bg-[#0A0A0F] p-3 text-xs">
                <p className="font-bold text-white">
                  {tier.display_name} — {formatINR(tier.final_price)}
                </p>
                <ul className="mt-1.5 space-y-1 text-zinc-400">
                  {tier.breakdown.map((b, i) => (
                    <li key={i} className="flex justify-between">
                      <span>{b.factor}</span>
                      <span className="font-mono text-zinc-200">
                        {b.multiplier ? `×${b.multiplier}` : formatINR(b.value || "0")}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
        {/* Auditorium Seat Map */}
        <div className="rounded-3xl border border-white/10 bg-[#14141C] p-5 sm:p-8 lg:col-span-2">
          <div className="mx-auto mb-10 max-w-md text-center">
            <div className="screen-arc mx-auto h-6 w-full" />
            <p className="mt-2 text-[10px] font-bold uppercase tracking-[0.35em] text-zinc-500">
              All Eyes This Way · {data.show.screen_type}
            </p>
          </div>

          <div className="overflow-x-auto pb-4">
            <div className="mx-auto flex w-max flex-col gap-2.5">
              {rowsMap.map((row) => (
                <div key={row.rowLabel} className="flex items-center gap-2">
                  <span className="w-6 text-center text-xs font-bold text-zinc-500">
                    {row.rowLabel}
                  </span>

                  <div className="flex items-center gap-1.5">
                    {row.nodes.map((node, idx) => {
                      if ("isAisle" in node) {
                        return <div key={`gap-${idx}`} className="w-5 sm:w-7" aria-hidden="true" />;
                      }
                      const seat = node;
                      const isSelected = selectedIds.includes(seat.id);
                      const isHeldByOther = seat.status === "HELD" && !seat.is_held_by_me;
                      const isUnavailable =
                        seat.status === "BOOKED" || seat.status === "BLOCKED" || isHeldByOther;

                      let seatClasses =
                        "border-emerald-500/60 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/25";
                      if (seat.category_name === "PREMIUM") {
                        seatClasses =
                          "border-blue-500/60 bg-blue-500/10 text-blue-300 hover:bg-blue-500/25";
                      } else if (seat.category_name === "RECLINER") {
                        seatClasses =
                          "border-amber-500/70 bg-amber-500/15 text-amber-300 hover:bg-amber-500/30";
                      }

                      if (isSelected || seat.is_held_by_me) {
                        seatClasses =
                          "border-[#E50914] bg-[#E50914] text-white shadow-glow scale-105";
                      } else if (seat.status === "BOOKED") {
                        seatClasses =
                          "cursor-not-allowed border-zinc-700 bg-zinc-800/80 text-zinc-600";
                      } else if (isHeldByOther) {
                        seatClasses =
                          "cursor-not-allowed border-amber-500/40 bg-amber-500/20 text-amber-500/70";
                      } else if (seat.status === "BLOCKED") {
                        seatClasses =
                          "cursor-not-allowed border-zinc-800 bg-zinc-900 text-zinc-700 opacity-40";
                      }

                      return (
                        <motion.button
                          key={seat.id}
                          type="button"
                          whileTap={!isUnavailable ? { scale: 0.9 } : undefined}
                          disabled={isUnavailable}
                          onClick={() => toggleSeat(seat)}
                          aria-label={`Row ${seat.row_label} Seat ${seat.seat_number}, ${seat.category_display}, ${formatINR(seat.final_price)}, ${seat.status}`}
                          title={`${seat.row_label}${seat.seat_number} · ${seat.category_display} · ${formatINR(seat.final_price)} (${seat.status})`}
                          className={`flex h-8 w-8 items-center justify-center rounded-t-lg rounded-b-sm border text-[11px] font-bold transition sm:h-9 sm:w-9 ${seatClasses}`}
                        >
                          {seat.is_accessible ? (
                            <Accessibility className="h-3.5 w-3.5" />
                          ) : (
                            seat.seat_number
                          )}
                        </motion.button>
                      );
                    })}
                  </div>

                  <span className="w-6 text-center text-xs font-bold text-zinc-500">
                    {row.rowLabel}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* State Legend */}
          <div className="mt-6 flex flex-wrap justify-center gap-5 border-t border-white/10 pt-5 text-xs text-zinc-400">
            <span className="flex items-center gap-1.5">
              <span className="h-4 w-4 rounded border border-emerald-500/60 bg-emerald-500/15" /> Available
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-4 w-4 rounded border border-[#E50914] bg-[#E50914]" /> Selected / Held by You
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-4 w-4 rounded border border-amber-500/40 bg-amber-500/20" /> Temporarily Held
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-4 w-4 rounded border border-zinc-700 bg-zinc-800" /> Booked
            </span>
          </div>
        </div>

        {/* Right Panel: Summary + Optional F&B Add-ons */}
        <div className="space-y-5">
          <div className="rounded-3xl border border-white/10 bg-[#14141C] p-6">
            <h2 className="font-display text-lg font-bold text-white">Booking Summary</h2>

            {selectedSeats.length === 0 ? (
              <p className="mt-4 text-sm text-zinc-400">
                Click available seats on the auditorium map to begin.
              </p>
            ) : (
              <div className="mt-4 space-y-3">
                <div className="flex flex-wrap gap-1.5">
                  {selectedSeats.map((s) => (
                    <span
                      key={s.id}
                      className="rounded-lg border border-[#E50914]/40 bg-[#E50914]/15 px-2.5 py-1 text-xs font-bold text-white"
                    >
                      {s.row_label}
                      {s.seat_number} · {formatINR(s.final_price)}
                    </span>
                  ))}
                </div>

                <div className="space-y-1.5 border-t border-white/10 pt-3 text-sm">
                  <div className="flex justify-between text-zinc-300">
                    <span>Tickets ({selectedSeats.length})</span>
                    <span className="font-semibold text-white">{formatINR(ticketTotal)}</span>
                  </div>
                  {foodTotal > 0 && (
                    <div className="flex justify-between text-zinc-300">
                      <span>Food & Beverage</span>
                      <span className="font-semibold text-white">{formatINR(foodTotal)}</span>
                    </div>
                  )}
                  <div className="flex justify-between text-xs text-zinc-500">
                    <span>Est. Convenience & GST</span>
                    <span>Calculated at Checkout</span>
                  </div>
                </div>

                {!activeHold ? (
                  <button
                    type="button"
                    disabled={locking}
                    onClick={handleLockSeats}
                    className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-[#E50914] py-3 text-sm font-bold text-white shadow-glow transition hover:bg-[#FF2E38] disabled:opacity-50"
                  >
                    <Lock className="h-4 w-4" />
                    {locking ? "Locking Seats..." : `Lock ${selectedSeats.length} Seat(s) for 5:00`}
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={proceeding}
                    onClick={handleProceedToCheckout}
                    className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-600 py-3 text-sm font-bold text-white transition hover:bg-emerald-500 disabled:opacity-50"
                  >
                    {proceeding ? "Preparing Checkout..." : "Proceed to Payment"}
                    <ArrowRight className="h-4 w-4" />
                  </button>
                )}
              </div>
            )}
          </div>

          {/* Theatre Food & Beverage Add-ons */}
          {foodItems.length > 0 && (
            <div className="rounded-3xl border border-white/10 bg-[#14141C] p-6">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="flex items-center gap-2 font-display text-base font-bold text-white">
                  <ShoppingBag className="h-4 w-4 text-[#E50914]" />
                  Grab a Bite (Pre-order)
                </h3>
                {!activeHold && (
                  <span className="text-[11px] text-amber-400">Lock seats to attach</span>
                )}
              </div>

              <div className="max-h-80 space-y-2.5 overflow-y-auto pr-1">
                {foodItems.map((item) => {
                  const qty = foodCart[item.id] || 0;
                  return (
                    <div
                      key={item.id}
                      className="flex items-center justify-between gap-3 rounded-xl border border-white/5 bg-[#0A0A0F] p-3"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-1.5">
                          <span
                            className={`h-2.5 w-2.5 shrink-0 rounded-full ${
                              item.is_veg ? "bg-emerald-500" : "bg-red-500"
                            }`}
                            title={item.is_veg ? "Veg" : "Non-Veg"}
                          />
                          <p className="truncate text-xs font-bold text-white">{item.name}</p>
                          {item.is_combo && (
                            <span className="inline-flex items-center gap-0.5 rounded bg-amber-500/20 px-1.5 py-0.5 text-[9px] font-bold text-amber-300">
                              <Sparkles className="h-2.5 w-2.5" /> COMBO
                            </span>
                          )}
                        </div>
                        <p className="mt-0.5 text-xs font-semibold text-zinc-300">
                          {formatINR(item.price)}
                          <span className="ml-2 text-[10px] font-normal text-zinc-500">
                            {item.stock_qty} left
                          </span>
                        </p>
                      </div>

                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => updateFoodQty(item, -1)}
                          disabled={qty === 0}
                          aria-label={`Remove ${item.name}`}
                          className="rounded-lg border border-white/10 p-1 text-zinc-300 hover:bg-white/5 disabled:opacity-30"
                        >
                          <Minus className="h-3.5 w-3.5" />
                        </button>
                        <span className="w-5 text-center text-xs font-bold text-white">{qty}</span>
                        <button
                          type="button"
                          onClick={() => updateFoodQty(item, 1)}
                          disabled={qty >= item.stock_qty}
                          aria-label={`Add ${item.name}`}
                          className="rounded-lg border border-white/10 p-1 text-zinc-300 hover:bg-white/5 disabled:opacity-30"
                        >
                          <Plus className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
