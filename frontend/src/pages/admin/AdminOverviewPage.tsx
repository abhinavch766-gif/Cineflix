import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CreditCard, Film, IndianRupee, Ticket, Users } from "lucide-react";
import { api } from "../../api/client";
import { DashboardSkeleton } from "../../components/ui/Skeleton";
import { formatINR } from "../../utils/format";

interface AnalyticsData {
  kpis: {
    total_confirmed_bookings: number;
    total_all_bookings: number;
    cancelled_bookings: number;
    cancellation_rate_percent: number;
    gross_revenue: number;
    ticket_revenue: number;
    food_revenue: number;
    occupancy_percent: number;
    payment_success_rate: number;
    total_customers: number;
    active_shows: number;
  };
  daily_trends: Array<{ date: string; bookings: number; revenue: number; ticket_revenue: number; food_revenue: number }>;
  monthly_trends: Array<{ month: string; bookings: number; revenue: number }>;
  theatre_performance: Array<{ theatre_name: string; city: string; bookings: number; revenue: number; occupancy_percent: number }>;
  movie_performance: Array<{ title: string; bookings: number; revenue: number; tickets_sold: number }>;
  show_occupancy: Array<{ show_id: number; movie_title: string; theatre_name: string; booked_seats: number; total_seats: number; occupancy_percent: number }>;
  food_analytics: {
    top_items: Array<{ name: string; units_sold: number; revenue: number }>;
    low_stock_items: Array<{ id: number; name: string; theatre__name: string; stock_qty: number }>;
  };
  payment_analytics: {
    by_status: Array<{ status: string; count: number; amount: number }>;
    by_method: Array<{ method: string; count: number; amount: number }>;
  };
  refund_analytics: {
    total_refunds: number;
    processed_refunds: number;
    pending_refunds: number;
    refunded_amount: number;
  };
  customer_trends: {
    total_customers: number;
    top_customers: Array<{ email: string; full_name: string; bookings: number; total_spent: number }>;
  };
}

const PIE_COLORS = ["#E50914", "#3B82F6", "#F59E0B", "#10B981"];

export function AdminOverviewPage() {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [days, setDays] = useState(30);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .get<AnalyticsData>(`/analytics/admin/overview/?days=${days}`)
      .then((res) => setData(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [days]);

  if (loading || !data) return <DashboardSkeleton />;

  const kpiCards = [
    {
      label: "Gross Revenue",
      value: formatINR(data.kpis.gross_revenue),
      sub: `Tickets ${formatINR(data.kpis.ticket_revenue)} · F&B ${formatINR(data.kpis.food_revenue)}`,
      icon: IndianRupee,
    },
    {
      label: "Confirmed Bookings",
      value: String(data.kpis.total_confirmed_bookings),
      sub: `${data.kpis.cancelled_bookings} cancelled (${data.kpis.cancellation_rate_percent}%)`,
      icon: Ticket,
    },
    {
      label: "Avg Occupancy",
      value: `${data.kpis.occupancy_percent}%`,
      sub: `${data.kpis.active_shows} active scheduled shows`,
      icon: Film,
    },
    {
      label: "Payment Success Rate",
      value: `${data.kpis.payment_success_rate}%`,
      sub: `${data.kpis.total_customers} registered customers`,
      icon: CreditCard,
    },
  ];

  return (
    <div className="space-y-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-white">Executive Analytics</h1>
          <p className="text-sm text-zinc-400">Live aggregations computed directly from MySQL InnoDB records</p>
        </div>
        <select
          aria-label="Date range"
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
          className="rounded-xl border border-white/10 bg-[#14141C] px-3.5 py-2 text-xs font-semibold text-white"
        >
          <option value={7}>Last 7 Days</option>
          <option value={30}>Last 30 Days</option>
          <option value={90}>Last 90 Days</option>
        </select>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpiCards.map(({ label, value, sub, icon: Icon }) => (
          <div key={label} className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-zinc-400">{label}</span>
              <Icon className="h-4 w-4 text-[#E50914]" />
            </div>
            <p className="mt-2 font-display text-2xl font-extrabold text-white">{value}</p>
            <p className="mt-1 text-xs text-zinc-500">{sub}</p>
          </div>
        ))}
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
          <h2 className="mb-4 font-display text-base font-bold text-white">Daily Revenue Trend</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.daily_trends}>
                <defs>
                  <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#E50914" stopOpacity={0.6} />
                    <stop offset="95%" stopColor="#E50914" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#272736" />
                <XAxis dataKey="date" stroke="#71717a" fontSize={11} />
                <YAxis stroke="#71717a" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#14141C", borderColor: "#2A2A38", color: "#fff" }} />
                <Area type="monotone" dataKey="revenue" stroke="#E50914" fillOpacity={1} fill="url(#revGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
          <h2 className="mb-4 font-display text-base font-bold text-white">Movie Revenue Performance</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.movie_performance}>
                <CartesianGrid strokeDasharray="3 3" stroke="#272736" />
                <XAxis dataKey="title" stroke="#71717a" fontSize={10} tickFormatter={(v) => v.slice(0, 12)} />
                <YAxis stroke="#71717a" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#14141C", borderColor: "#2A2A38", color: "#fff" }} />
                <Bar dataKey="revenue" fill="#E50914" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5 lg:col-span-2">
          <h2 className="mb-4 font-display text-base font-bold text-white">Theatre-Wise Revenue & Occupancy</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.theatre_performance}>
                <CartesianGrid strokeDasharray="3 3" stroke="#272736" />
                <XAxis dataKey="theatre_name" stroke="#71717a" fontSize={10} tickFormatter={(v) => v.replace("CINEFLIX ", "").slice(0, 14)} />
                <YAxis stroke="#71717a" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#14141C", borderColor: "#2A2A38", color: "#fff" }} />
                <Bar dataKey="revenue" fill="#3B82F6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
          <h2 className="mb-4 font-display text-base font-bold text-white">Payment Methods Split</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.payment_analytics.by_method}
                  dataKey="count"
                  nameKey="method"
                  cx="50%"
                  cy="50%"
                  outerRadius={75}
                  label
                >
                  {data.payment_analytics.by_method.map((_, i) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: "#14141C", borderColor: "#2A2A38", color: "#fff" }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 flex justify-between border-t border-white/10 pt-3 text-xs text-zinc-400">
            <span>Refunds Processed: {data.refund_analytics.processed_refunds}</span>
            <span>{formatINR(data.refund_analytics.refunded_amount)}</span>
          </div>
        </div>
      </div>

      {/* Bottom Operational Tables */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
          <h2 className="mb-3 flex items-center gap-2 font-display text-base font-bold text-white">
            <Users className="h-4 w-4 text-[#E50914]" /> Top Customers
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-white/10 text-zinc-400">
                  <th className="py-2">Customer</th>
                  <th className="py-2">Bookings</th>
                  <th className="py-2 text-right">Total Spent</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {data.customer_trends.top_customers.map((c) => (
                  <tr key={c.email}>
                    <td className="py-2.5 font-medium text-white">
                      {c.full_name} <span className="block text-[10px] text-zinc-500">{c.email}</span>
                    </td>
                    <td className="py-2.5 text-zinc-300">{c.bookings}</td>
                    <td className="py-2.5 text-right font-bold text-emerald-400">{formatINR(c.total_spent)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
          <h2 className="mb-3 font-display text-base font-bold text-white">Show-Wise Occupancy</h2>
          <div className="max-h-64 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-white/10 text-zinc-400">
                  <th className="py-2">Movie & Theatre</th>
                  <th className="py-2">Booked</th>
                  <th className="py-2 text-right">Occupancy</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {data.show_occupancy.map((s) => (
                  <tr key={s.show_id}>
                    <td className="py-2">
                      <span className="font-semibold text-white">{s.movie_title}</span>
                      <span className="block text-[10px] text-zinc-500">{s.theatre_name}</span>
                    </td>
                    <td className="py-2 text-zinc-300">
                      {s.booked_seats}/{s.total_seats}
                    </td>
                    <td className="py-2 text-right font-bold text-amber-400">{s.occupancy_percent}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
