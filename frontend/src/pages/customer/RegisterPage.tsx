import React, { useState } from "react";
import { Film, Lock, Mail, Phone, User as UserIcon } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { getApiErrorMessage } from "../../api/client";
import { useAuth } from "../../hooks/useAuth";
import { useToast } from "../../hooks/useToast";

export function RegisterPage() {
  const { register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await register({ full_name: fullName, email, phone, password });
      showToast("Welcome to CINEFLIX! Account created.", "success");
      navigate("/");
    } catch (err) {
      showToast(getApiErrorMessage(err, "Registration failed."), "error");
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
          <h1 className="font-display text-2xl font-extrabold text-white">Join CINEFLIX</h1>
          <p className="mt-1 text-sm text-zinc-400">Create your moviegoer account in seconds</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="reg-name" className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Full Name
            </label>
            <div className="relative">
              <UserIcon className="absolute left-3.5 top-3 h-4 w-4 text-zinc-500" />
              <input
                id="reg-name"
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Aarav Sharma"
                className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] py-2.5 pl-10 pr-4 text-sm text-white placeholder:text-zinc-600 focus:border-[#E50914] focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label htmlFor="reg-email" className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Email Address
            </label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-3 h-4 w-4 text-zinc-500" />
              <input
                id="reg-email"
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
            <label htmlFor="reg-phone" className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Mobile Number (Optional)
            </label>
            <div className="relative">
              <Phone className="absolute left-3.5 top-3 h-4 w-4 text-zinc-500" />
              <input
                id="reg-phone"
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+91 98765 43210"
                className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] py-2.5 pl-10 pr-4 text-sm text-white placeholder:text-zinc-600 focus:border-[#E50914] focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label htmlFor="reg-pass" className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Password (min 8 chars)
            </label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-3 h-4 w-4 text-zinc-500" />
              <input
                id="reg-pass"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Strong password"
                className="w-full rounded-xl border border-white/10 bg-[#0A0A0F] py-2.5 pl-10 pr-4 text-sm text-white placeholder:text-zinc-600 focus:border-[#E50914] focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-[#E50914] py-3 text-sm font-bold text-white shadow-glow transition hover:bg-[#FF2E38] disabled:opacity-50"
          >
            {submitting ? "Creating account..." : "Create Account"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-zinc-400">
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-[#E50914] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
