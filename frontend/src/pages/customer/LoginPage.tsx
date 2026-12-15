import React, { useState } from "react";
import { Film, Lock, Mail } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { getApiErrorMessage } from "../../api/client";
import { useAuth } from "../../hooks/useAuth";
import { useToast } from "../../hooks/useToast";

export function LoginPage() {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = (location.state as { from?: string })?.from || "/";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const user = await login(email, password);
      showToast(`Welcome back, ${user.full_name}!`, "success");
      navigate(user.role === "ADMIN" ? "/admin" : redirectTo, { replace: true });
    } catch (err) {
      showToast(getApiErrorMessage(err, "Invalid email or password."), "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-12">
      <div className="w-full max-w-md rounded-3xl border border-white/10 bg-[#14141C] p-8 shadow-card">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#E50914] shadow-glow">
            <Film className="h-6 w-6 text-white" />
          </div>
          <h1 className="font-display text-2xl font-extrabold text-white">Sign in to CINEFLIX</h1>
          <p className="mt-1 text-sm text-zinc-400">Book tickets, manage holds, and access e-tickets</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="login-email" className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Email Address
            </label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-3 h-4 w-4 text-zinc-500" />
              <input
                id="login-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] py-2.5 pl-10 pr-4 text-sm text-white placeholder:text-zinc-600 focus:border-[#E50914] focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label htmlFor="login-password" className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Password
            </label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-3 h-4 w-4 text-zinc-500" />
              <input
                id="login-password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] py-2.5 pl-10 pr-4 text-sm text-white placeholder:text-zinc-600 focus:border-[#E50914] focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-[#E50914] py-3 text-sm font-bold text-white shadow-glow transition hover:bg-[#FF2E38] disabled:opacity-50"
          >
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        {/* Quick demo credentials for presentation */}
        <div className="mt-6 rounded-2xl border border-white/10 bg-white/[0.02] p-3.5 text-xs text-zinc-400">
          <p className="mb-2 font-semibold text-zinc-300">Quick Demo Fill (Seeded Accounts):</p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => {
                setEmail("aarav@cineflix.local");
                setPassword("Customer@123");
              }}
              className="flex-1 rounded-lg border border-white/10 bg-[#1C1C28] px-2.5 py-1.5 font-medium text-zinc-200 hover:border-white/25"
            >
              Demo Customer
            </button>
            <button
              type="button"
              onClick={() => {
                setEmail("admin@cineflix.local");
                setPassword("Admin@12345");
              }}
              className="flex-1 rounded-lg border border-amber-500/30 bg-amber-500/10 px-2.5 py-1.5 font-medium text-amber-300 hover:bg-amber-500/20"
            >
              Demo Admin
            </button>
          </div>
        </div>

        <p className="mt-6 text-center text-sm text-zinc-400">
          New to CINEFLIX?{" "}
          <Link to="/register" className="font-semibold text-[#E50914] hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}
