import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Self-contained server bundle for the Docker image. Vercel builds its own
  // output (it sets VERCEL=1), and `next dev` ignores it.
  output: process.env.VERCEL ? undefined : "standalone",
  // Retired tools: send old links and search results to the PDF hub.
  async redirects() {
    return ["/ocr-pdf", "/pdf-to-pdfa"].map((source) => ({
      source,
      destination: "/pdf",
      permanent: true,
    })).concat({ source: "/youtube-download", destination: "/social", permanent: true });
  },
};

export default nextConfig;
