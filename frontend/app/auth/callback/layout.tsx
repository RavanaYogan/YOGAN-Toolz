import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Signing in",
  description: "Sign in or create a free YOGAN-Toolz account.",
  robots: { index: false, follow: true },
};

export default function AuthCallbackLayout({ children }: { children: React.ReactNode }) {
  return children;
}
