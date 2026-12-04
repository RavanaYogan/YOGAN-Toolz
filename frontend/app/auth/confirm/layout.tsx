import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Confirming",
  description: "Sign in or create a free Dokumentz account.",
  robots: { index: false, follow: true },
};

export default function AuthConfirmLayout({ children }: { children: React.ReactNode }) {
  return children;
}
