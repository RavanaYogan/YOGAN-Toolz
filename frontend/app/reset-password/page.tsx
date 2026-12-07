"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { FormEvent } from "react";

import AuthCard, { AUTH_INPUT_CLASS } from "@/components/AuthCard";
import { useAuth } from "@/lib/auth";
import { supabase } from "@/lib/supabase";

const MIN_PASSWORD_LENGTH = 8;

/** Reached from the reset email: the link signs the user in, then they pick a new password. */
export default function ResetPasswordPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (loading) return <AuthCard title="Checking your link...">{null}</AuthCard>;

  if (!user || !supabase) {
    return (
      <AuthCard title="Link expired" subtitle="Reset links work once and expire. Request a new one.">
        <Link href="/login" className="btn-liquid block px-8 py-3 text-center font-semibold">
          Back to sign in
        </Link>
      </AuthCard>
    );
  }
  const auth = supabase.auth;

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (password.length < MIN_PASSWORD_LENGTH) {
      setError(`Use at least ${MIN_PASSWORD_LENGTH} characters.`);
      return;
    }
    if (password !== confirm) {
      setError("The two passwords do not match.");
      return;
    }
    setBusy(true);
    const { error: updateError } = await auth.updateUser({ password });
    setBusy(false);
    if (updateError) setError(updateError.message);
    else router.replace("/");
  }

  return (
    <AuthCard title="Choose a new password" subtitle={user.email ?? undefined}>
      <form onSubmit={submit} className="space-y-4">
        <label className="block">
          <span className="mb-2 block text-sm font-medium">New password</span>
          <input
            type="password"
            required
            minLength={MIN_PASSWORD_LENGTH}
            autoComplete="new-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className={AUTH_INPUT_CLASS}
          />
        </label>
        <label className="block">
          <span className="mb-2 block text-sm font-medium">Confirm password</span>
          <input
            type="password"
            required
            autoComplete="new-password"
            value={confirm}
            onChange={(event) => setConfirm(event.target.value)}
            className={AUTH_INPUT_CLASS}
          />
        </label>
        {error && <p role="alert" className="text-sm text-rose-700 dark:text-rose-300">{error}</p>}
        <button type="submit" disabled={busy} className="btn-liquid w-full px-8 py-3 font-semibold">
          {busy ? "Saving..." : "Save password"}
        </button>
      </form>
    </AuthCard>
  );
}
