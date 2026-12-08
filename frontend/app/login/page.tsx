"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { GraduationCap, Lock, Mail, ShieldCheck } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { Button, Input } from "@/components/ui/primitives";
import { ApiError } from "@/lib/api";

const DEMO_ACCOUNTS = [
  { role: "Admin", email: "admin@edupredict.edu", pass: "Admin@12345" },
  { role: "Teacher", email: "sarah.khan@edupredict.edu", pass: "Teacher@12345" },
  { role: "Student", email: "ali.raza@edupredict.edu", pass: "Student@12345" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to sign in. Check API connectivity.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col lg:flex-row">
      {/* Left Brand Panel */}
      <div className="flex flex-col justify-between bg-gradient-to-br from-navy-900 via-navy-800 to-navy-700 p-8 text-white lg:w-5/12 lg:p-12">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/10 ring-1 ring-white/20">
            <GraduationCap className="h-6 w-6 text-sky-300" />
          </div>
          <div>
            <div className="text-lg font-bold tracking-tight">EduPredict AI</div>
            <div className="text-xs text-sky-200/80">University Early Warning Platform</div>
          </div>
        </div>

        <div className="my-10 space-y-5">
          <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-sky-200">
            <ShieldCheck className="h-3.5 w-3.5" />
            Explainable AI Academic Support
          </div>
          <h1 className="text-2xl font-bold leading-snug sm:text-3xl">
            Proactive student success insights powered by calibrated ML & SHAP.
          </h1>
          <p className="text-sm leading-relaxed text-slate-200/90">
            Identify academic risk indicators early, understand the underlying contributing factors,
            and coordinate timely faculty interventions before semester outcomes decline.
          </p>
        </div>

        <div className="border-t border-white/10 pt-5 text-xs text-slate-300/80">
          Predictions act strictly as faculty decision-support indicators, never automated student penalties.
        </div>
      </div>

      {/* Right Login Form */}
      <div className="flex flex-1 items-center justify-center bg-slate-50 p-6 sm:p-12">
        <div className="w-full max-w-md space-y-6 rounded-2xl border border-slate-200 bg-white p-8 shadow-card">
          <div>
            <h2 className="text-xl font-bold text-navy-900">Sign in to EduPredict AI</h2>
            <p className="mt-1 text-xs text-slate-500">
              Enter your university credentials to access your role-based portal.
            </p>
          </div>

          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                University Email
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <Input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@edupredict.edu"
                  className="pl-9"
                />
              </div>
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label className="text-xs font-semibold text-slate-700">Password</label>
                <Link
                  href="/forgot-password"
                  className="text-xs font-medium text-navy-700 hover:underline"
                >
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <Input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="pl-9"
                />
              </div>
            </div>

            <Button type="submit" disabled={submitting} className="w-full">
              {submitting ? "Signing in..." : "Sign In"}
            </Button>
          </form>

          {process.env.NODE_ENV !== "production" && (
            <div className="border-t border-slate-100 pt-4">
              <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                Development Sandbox Accounts (Synthetic Demo)
              </div>
              <div className="grid grid-cols-3 gap-2">
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.role}
                    type="button"
                    onClick={() => {
                      setEmail(acc.email);
                      setPassword(acc.pass);
                    }}
                    className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-2 text-xs font-medium text-navy-800 hover:border-navy-300 hover:bg-navy-50"
                  >
                    {acc.role}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
