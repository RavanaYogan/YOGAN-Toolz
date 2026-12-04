import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

import Link from "next/link";

import Header from "@/components/Header";
import { AuthProvider } from "@/lib/auth";
import { HOSTED, RETENTION_MINUTES, SITE_NAME, SITE_URL } from "@/lib/site";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const DEFAULT_TITLE = "Free PDF Tools Online: Compress, Merge, Edit and Convert PDF";
const DEFAULT_DESCRIPTION =
  "41 free online tools to compress, merge, split, edit, convert, OCR, protect and unlock PDFs, plus image and video tools. No watermark, no ads, private by design.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: `${DEFAULT_TITLE} | ${SITE_NAME}`, template: `%s | ${SITE_NAME}` },
  description: DEFAULT_DESCRIPTION,
  applicationName: SITE_NAME,
  keywords: [
    "yogan toolz",
    "yogan tools",
    "pdf tools",
    "compress pdf",
    "merge pdf",
    "edit pdf",
    "split pdf",
    "pdf to jpg",
    "jpg to pdf",
    "free pdf editor online",
    "ilovepdf alternative",
    "smallpdf alternative",
  ],
  authors: [{ name: "Ravana Yogan", url: "https://github.com/RavanaYogan" }],
  creator: "Ravana Yogan",
  alternates: { canonical: "/" },
  openGraph: {
    type: "website",
    siteName: SITE_NAME,
    title: DEFAULT_TITLE,
    description: DEFAULT_DESCRIPTION,
    url: "/",
    locale: "en_US",
  },
  twitter: { card: "summary_large_image", title: DEFAULT_TITLE, description: DEFAULT_DESCRIPTION },
  robots: { index: true, follow: true, googleBot: { index: true, follow: true, "max-image-preview": "large" } },
  verification: process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION
    ? { google: process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION }
    : undefined,
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      // Next needs this marker to suppress smooth scrolling during route
      // transitions; without it every navigation animates the scroll reset.
      data-scroll-behavior="smooth"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-background text-foreground">
        <AuthProvider>
          <Header />
          {children}
        </AuthProvider>
        <footer className="mx-auto mt-auto w-full max-w-7xl px-6 pb-10 pt-20 text-center text-xs text-faint">
          {HOSTED ? (
            <p>
              Free forever. Files are private to your account and deleted after{" "}
              {RETENTION_MINUTES} minutes. No ads, no tracking.
            </p>
          ) : (
            <p>
              Your files never leave this machine. No accounts, no telemetry. Only
              YouTube download reaches the internet.
            </p>
          )}
          <nav className="mt-3 flex flex-wrap justify-center gap-x-5 gap-y-2">
            <Link href="/pdf" className="hover:text-foreground">PDF tools</Link>
            <Link href="/images" className="hover:text-foreground">Image tools</Link>
            <Link href="/videos" className="hover:text-foreground">Video tools</Link>
            {HOSTED && <Link href="/privacy" className="hover:text-foreground">Privacy</Link>}
            {HOSTED && <Link href="/terms" className="hover:text-foreground">Terms</Link>}
            <a href="https://github.com/RavanaYogan/YOGAN-Toolz" className="hover:text-foreground">
              Open source on GitHub
            </a>
          </nav>
        </footer>
      </body>
    </html>
  );
}
