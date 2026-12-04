/**
 * Deployment facts, read once from build-time env.
 *
 * Self-hosted (no Supabase keys): no login, files stay on the user's machine.
 * Hosted (keys set): sign-in required, files processed on our server.
 */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000").replace(/\/$/, "");
export const SITE_NAME = "YOGAN-Toolz";

export const HOSTED = Boolean(
  process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
);

/** Off on the hosted site: downloading from YouTube on a shared server is not ours to offer. */
export const YOUTUBE_ENABLED = process.env.NEXT_PUBLIC_ENABLE_YOUTUBE !== "false";

/** Minutes an upload or result lives on the server before it is deleted. */
export const RETENTION_MINUTES = 15;
