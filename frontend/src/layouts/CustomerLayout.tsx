import React, { useEffect, useState } from "react";
import {
  Bell,
  Bookmark,
  Film,
  LogOut,
  MapPin,
  Menu,
  ShieldCheck,
  Ticket,
  User as UserIcon,
  X,
} from "lucide-react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../hooks/useAuth";
import { useCity } from "../hooks/useCity";
import type { NotificationItem } from "../types";

export function CustomerLayout() {
  const { user, logout } = useAuth();
  const { cities, selectedCityId, setSelectedCityId } = useCity();
  const navigate = useNavigate();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const loadNotifications = async () => {
    if (!user) return;
    try {
      const res = await api.get<{ unread_count: number; results: NotificationItem[] }>(
        "/notifications/"
      );
      setNotifications(res.data.results);
      setUnreadCount(res.data.unread_count);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadNotifications();
  }, [user]);

  const markAllRead = async () => {
    try {
      await api.post("/notifications/read-all/");
      setUnreadCount(0);
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch {
      // ignore
    }
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `text-sm font-medium transition ${
      isActive ? "text-white" : "text-zinc-400 hover:text-white"
    }`;

  return (
    <div className="flex min-h-screen flex-col bg-[#0A0A0F] text-zinc-100">
      <header className="sticky top-0 z-40 border-b border-white/10 bg-[#0A0A0F]/85 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-8">
            <Link to="/" className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#E50914] shadow-glow">
                <Film className="h-5 w-5 text-white" />
              </span>
              <span className="font-display text-xl font-extrabold tracking-tight text-white">
                CINE<span className="text-[#E50914]">FLIX</span>
              </span>
            </Link>

            <nav className="hidden items-center gap-6 md:flex" aria-label="Primary Navigation">
              <NavLink to="/" end className={navLinkClass}>
                Home
              </NavLink>
              <NavLink to="/explore" className={navLinkClass}>
                Movies
              </NavLink>
              <NavLink to="/theatres" className={navLinkClass}>
                Theatres
              </NavLink>
              {user && (
                <>
                  <NavLink to="/my-bookings" className={navLinkClass}>
                    My Bookings
                  </NavLink>
                  <NavLink to="/watchlist" className={navLinkClass}>
                    Watchlist
                  </NavLink>
                </>
              )}
            </nav>
          </div>

          <div className="flex items-center gap-3">
            {/* City Selector */}
            <label className="hidden items-center gap-1.5 rounded-full border border-white/10 bg-[#14141C] px-3 py-1.5 text-xs text-zinc-200 sm:flex">
              <MapPin className="h-3.5 w-3.5 text-[#E50914]" />
              <select
                aria-label="Select city"
                value={selectedCityId ?? ""}
                onChange={(e) => setSelectedCityId(e.target.value ? Number(e.target.value) : null)}
                className="bg-transparent pr-1 text-xs font-medium text-white focus:outline-none"
              >
                <option value="" className="bg-[#14141C]">
                  All Cities
                </option>
                {cities.map((c) => (
                  <option key={c.id} value={c.id} className="bg-[#14141C]">
                    {c.name}
                  </option>
                ))}
              </select>
            </label>

            {user ? (
              <>
                {user.role === "ADMIN" && (
                  <Link
                    to="/admin"
                    className="hidden items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 transition hover:bg-amber-500/20 lg:flex"
                  >
                    <ShieldCheck className="h-3.5 w-3.5" />
                    Admin Studio
                  </Link>
                )}

                <div className="relative">
                  <button
                    type="button"
                    aria-label="Notifications"
                    onClick={() => {
                      setNotifOpen((v) => !v);
                      loadNotifications();
                    }}
                    className="relative rounded-full border border-white/10 bg-[#14141C] p-2 text-zinc-300 transition hover:border-white/25 hover:text-white"
                  >
                    <Bell className="h-4 w-4" />
                    {unreadCount > 0 && (
                      <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#E50914] px-1 text-[10px] font-bold text-white">
                        {unreadCount}
                      </span>
                    )}
                  </button>

                  {notifOpen && (
                    <div className="absolute right-0 mt-2 w-80 rounded-2xl border border-white/10 bg-[#14141C] p-3 shadow-card">
                      <div className="mb-2 flex items-center justify-between border-b border-white/10 pb-2">
                        <span className="text-xs font-bold uppercase tracking-wider text-zinc-400">
                          Notifications
                        </span>
                        {unreadCount > 0 && (
                          <button
                            type="button"
                            onClick={markAllRead}
                            className="text-xs font-medium text-[#E50914] hover:underline"
                          >
                            Mark all read
                          </button>
                        )}
                      </div>
                      <div className="max-h-72 space-y-2 overflow-y-auto">
                        {notifications.length === 0 ? (
                          <p className="py-4 text-center text-xs text-zinc-500">
                            No notifications yet.
                          </p>
                        ) : (
                          notifications.slice(0, 8).map((n) => (
                            <div
                              key={n.id}
                              className={`rounded-xl p-2.5 text-xs ${
                                n.is_read ? "bg-white/[0.02] text-zinc-400" : "bg-[#E50914]/10 text-zinc-100"
                              }`}
                            >
                              <p className="font-semibold">{n.title}</p>
                              <p className="mt-0.5 text-[11px] opacity-85">{n.message}</p>
                            </div>
                          ))
                        )}
                      </div>
                    </div>
                  )}
                </div>

                <Link
                  to="/profile"
                  className="hidden items-center gap-2 rounded-full border border-white/10 bg-[#14141C] px-3 py-1.5 text-xs font-medium text-zinc-200 transition hover:border-white/25 sm:flex"
                >
                  <UserIcon className="h-3.5 w-3.5 text-[#E50914]" />
                  <span className="max-w-[110px] truncate">{user.full_name}</span>
                </Link>

                <button
                  type="button"
                  onClick={async () => {
                    await logout();
                    navigate("/");
                  }}
                  aria-label="Logout"
                  className="rounded-full border border-white/10 bg-[#14141C] p-2 text-zinc-400 transition hover:border-red-500/40 hover:text-red-400"
                >
                  <LogOut className="h-4 w-4" />
                </button>
              </>
            ) : (
              <div className="flex items-center gap-2">
                <Link
                  to="/login"
                  className="rounded-lg px-3.5 py-1.5 text-sm font-medium text-zinc-200 transition hover:text-white"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="rounded-lg bg-[#E50914] px-4 py-1.5 text-sm font-semibold text-white shadow-glow transition hover:bg-[#FF2E38]"
                >
                  Join Free
                </Link>
              </div>
            )}

            <button
              type="button"
              onClick={() => setMobileOpen((v) => !v)}
              aria-label="Toggle Menu"
              className="rounded-lg p-2 text-zinc-300 hover:bg-white/5 md:hidden"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Nav */}
        {mobileOpen && (
          <div className="border-t border-white/10 bg-[#14141C] px-4 py-4 md:hidden">
            <div className="flex flex-col gap-3">
              <Link to="/" onClick={() => setMobileOpen(false)} className="text-sm font-medium text-zinc-200">
                Home
              </Link>
              <Link to="/explore" onClick={() => setMobileOpen(false)} className="text-sm font-medium text-zinc-200">
                Movies
              </Link>
              <Link to="/theatres" onClick={() => setMobileOpen(false)} className="text-sm font-medium text-zinc-200">
                Theatres
              </Link>
              {user && (
                <>
                  <Link to="/my-bookings" onClick={() => setMobileOpen(false)} className="flex items-center gap-2 text-sm font-medium text-zinc-200">
                    <Ticket className="h-4 w-4 text-[#E50914]" /> My Bookings
                  </Link>
                  <Link to="/watchlist" onClick={() => setMobileOpen(false)} className="flex items-center gap-2 text-sm font-medium text-zinc-200">
                    <Bookmark className="h-4 w-4 text-[#E50914]" /> Watchlist
                  </Link>
                  {user.role === "ADMIN" && (
                    <Link to="/admin" onClick={() => setMobileOpen(false)} className="flex items-center gap-2 text-sm font-semibold text-amber-300">
                      <ShieldCheck className="h-4 w-4" /> Admin Studio
                    </Link>
                  )}
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="mt-16 border-t border-white/10 bg-[#0D0D14] py-10">
        <div className="mx-auto flex max-w-7xl flex-col justify-between gap-6 px-4 text-sm text-zinc-400 sm:flex-row sm:items-center sm:px-6 lg:px-8">
          <div>
            <p className="font-display text-lg font-bold text-white">
              CINE<span className="text-[#E50914]">FLIX</span>
            </p>
            <p className="mt-1 text-xs text-zinc-500">
              Transactional Seat Locking · Dynamic Pricing · Hybrid Recommendations · QR/PDF E-Tickets
            </p>
          </div>
          <div className="flex flex-wrap gap-5 text-xs">
            <Link to="/explore" className="hover:text-white">
              Explore Catalogue
            </Link>
            <Link to="/theatres" className="hover:text-white">
              Cinemas
            </Link>
            <Link to="/my-bookings" className="hover:text-white">
              Tickets & Refunds
            </Link>
            <a href="/api/docs/" target="_blank" rel="noreferrer" className="hover:text-white">
              Swagger API Docs
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
