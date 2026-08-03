import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

import Header from "@/components/Header";
import LiquidBackground from "@/components/LiquidBackground";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "YOGAN-Toolz",
  description: "Every tool you need to work with PDFs. All of it on your machine.",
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
        <LiquidBackground />
        <Header />
        {children}
        <footer className="mx-auto mt-auto w-full max-w-7xl px-6 pb-10 pt-20 text-center text-xs text-faint">
          Runs entirely on this machine. No uploads leave it, no accounts, no telemetry.
        </footer>
      </body>
    </html>
  );
}
