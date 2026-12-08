"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArrowLeft, MailCheck } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { Button, Input } from "@/components/ui/primitives";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await api.post<{ message: string; dev_reset_token?: string }>(
        "/api/auth/forgot-password",
        { email }
      );
      setMessage(res.message);
      setDevToken(res.dev_reset_token || null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to request reset.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <div className="w-full max-w-md space-y-5 rounded-2xl border border-slate-200 bg-white p-8 shadow-card">
        <Link href="/login" className="inline-flex items-center gap-1.5 text-xs font-medium text-navy-700 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Sign In
        </Link>

        <div>
          <h1 className="text-xl font-bold text-navy-900">Reset your password</h1>
          <p className="mt-1 text-xs text-slate-500">
            Enter your university email address to receive a password reset token.
          </p>
        </div>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">{error}</div>
        )}

        {message ? (
          <div className="space-y-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-800">
            <div className="flex items-center gap-2 font-semibold">
              <MailCheck className="h-4 w-4" /> Request Processed
            </div>
            <p>{message}</p>
            {devToken && (
              <div className="rounded-lg bg-white p-2.5 text-[11px] text-slate-700 border border-emerald-200">
                <div className="font-semibold">Dev Reset Token:</div>
                <code className="break-all">{devToken}</code>
                <div className="mt-2">
                  <Link
                    href={`/reset-password?token=${encodeURIComponent(devToken)}`}
                    className="font-semibold text-navy-700 underline"
                  >
                    Proceed to Reset Password →
                  </Link>
                </div>
              </div>
            )}
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@edupredict.edu"
            />
            <Button type="submit" disabled={loading} className="w-full">
              {loading ? "Submitting..." : "Send Reset Instructions"}
            </Button>
          </form>
        )}
      </div>
    </div>
  );
}
