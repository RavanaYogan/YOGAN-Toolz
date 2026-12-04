import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Self-contained server bundle for the Docker image. Vercel builds its own
  // output (it sets VERCEL=1), and `next dev` ignores it.
  output: process.env.VERCEL ? undefined : "standalone",
};

export default nextConfig;
