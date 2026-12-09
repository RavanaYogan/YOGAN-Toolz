"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { SignInDoodle } from "@/components/Doodles";
import { useAuth } from "@/lib/auth";
import { CONTACT_EMAIL, HOSTED, INVITE_ONLY, RETENTION_MINUTES } from "@/lib/site";

/**
 * On the hosted site a tool works only for a signed-in user, so every file is
 * tied to its owner. The page around it stays public, which keeps it indexable.
 */
export default function AuthGate({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const pathname = usePathname();

  if (!HOSTED || user) return <>{children}</>;

  if (loading) {
    return <div className="glass h-64 animate-pulse" aria-busy="true" />;
  }

  const next = encodeURIComponent(pathname);
  return (
    <div className="glass p-10 text-center">
      <span className="tile mx-auto flex h-16 w-16" aria-hidden>
        <SignInDoodle size={48} aria-hidden />
      </span>
      <h2 className="mt-6 text-2xl font-semibold tracking-tight">Sign in to use this tool</h2>
      <p className="mx-auto mt-2 max-w-md text-sm text-muted">
        {INVITE_ONLY ? "Invite-only for now, free for invited users." : "Free, with Google, GitHub or email."}{" "}
        Your files are private to your account and deleted automatically after{" "}
        {RETENTION_MINUTES} minutes.
      </p>
      <div className="mt-7 flex flex-col items-center justify-center gap-3 sm:flex-row">
        <Link href={`/login?next=${next}`} className="btn-liquid px-8 py-3 font-semibold">
          Sign in
        </Link>
        {INVITE_ONLY ? (
          <a
            href={`mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent("YOGAN-Toolz invite request")}`}
            className="btn-ghost px-6 py-3 text-sm font-medium"
          >
            Request an invite
          </a>
        ) : (
          <Link href={`/login?mode=signup&next=${next}`} className="btn-ghost px-6 py-3 text-sm font-medium">
            Create a free account
          </Link>
        )}
      </div>
    </div>
  );
}
