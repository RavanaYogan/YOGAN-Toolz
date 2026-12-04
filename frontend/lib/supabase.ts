import { createClient } from "@supabase/supabase-js";
import type { SupabaseClient } from "@supabase/supabase-js";

import { HOSTED } from "@/lib/site";

/** The browser's Supabase client, or null when self-hosted without login. */
export const supabase: SupabaseClient | null = HOSTED
  ? createClient(
      process.env.NEXT_PUBLIC_SUPABASE_URL as string,
      process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY as string,
      {
        auth: {
          flowType: "pkce",
          persistSession: true,
          autoRefreshToken: true,
          // Invite emails arrive as implicit-flow hashes; /auth/confirm takes those itself.
          detectSessionInUrl: () => false,
        },
      },
    )
  : null;

/** A fresh access token for the API, refreshed by supabase-js when close to expiry. */
export async function getAccessToken(): Promise<string | null> {
  if (!supabase) return null;
  const { data } = await supabase.auth.getSession();
  return data.session?.access_token ?? null;
}

/** Where a sign-in should land afterwards: only same-site paths, never an open redirect. */
export function safeNextPath(next: string | null): string {
  return next && next.startsWith("/") && !next.startsWith("//") ? next : "/";
}
