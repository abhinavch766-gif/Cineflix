import React, { useState } from "react";
import {
  Activity,
  ArrowLeft,
  BarChart3,
  Building2,
  CreditCard,
  Film,
  LogOut,
  Megaphone,
  Menu,
  MessageSquare,
  QrCode,
  Sliders,
  Ticket,
  UtensilsCrossed,
  X,
} from "lucide-react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

const NAV_ITEMS = [
  { to: "/admin", label: "Analytics Overview", icon: BarChart3, end: true },
  { to: "/admin/movies", label: "Movies & TMDB", icon: Film },
  { to: "/admin/theatres", label: "Theatres & Screens", icon: Building2 },
  { to: "/admin/shows-pricing", label: "Shows & Pricing", icon: Sliders },
  { to: "/admin/bookings", label: "Bookings & QR Gate", icon: QrCode },
  { to: "/admin/payments", label: "Payments & Refunds", icon: CreditCard },
  { to: "/admin/food", label: "Food & Inventory", icon: UtensilsCrossed },
  { to: "/admin/reviews", label: "Reviews Moderation", icon: MessageSquare },
  { to: "/admin/notifications", label: "Notifications", icon: Megaphone },
  { to: "/admin/audit-logs", label: "Audit Logs", icon: Activity },
];

export function AdminLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="flex min-h-screen bg-[#0A0A0F] text-zinc-100">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 transform border-r border-white/10 bg-[#101018] transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
          <Link to="/admin" className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#E50914]">
              <Ticket className="h-4 w-4 text-white" />
            </span>
            <span className="font-display text-lg font-extrabold tracking-tight text-white">
              CINE<span className="text-[#E50914]">ADMIN</span>
            </span>
          </Link>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="text-zinc-400 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "bg-[#E50914] text-white shadow-glow"
                    : "text-zinc-400 hover:bg-white/5 hover:text-white"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-white/10 p-3 space-y-2">
          <Link
            to="/"
            className="flex items-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-xs font-medium text-zinc-300 hover:bg-white/5"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Customer App
          </Link>
          <button
            type="button"
            onClick={async () => {
              await logout();
              navigate("/login");
            }}
            className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-red-400 hover:bg-red-500/10"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out ({user?.email})
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="flex h-16 items-center justify-between border-b border-white/10 bg-[#0A0A0F]/90 px-4 backdrop-blur-md sm:px-6">
          <button
            type="button"
            onClick={() => setSidebarOpen(true)}
            className="rounded-lg p-2 text-zinc-300 hover:bg-white/5 lg:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="text-sm text-zinc-400">
            Signed in as <span className="font-semibold text-white">{user?.full_name}</span>
          </div>
          <a
            href="/api/docs/"
            target="_blank"
            rel="noreferrer"
            className="rounded-lg border border-white/10 px-3 py-1.5 text-xs font-medium text-zinc-300 hover:border-white/25 hover:text-white"
          >
            OpenAPI Docs ↗
          </a>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
