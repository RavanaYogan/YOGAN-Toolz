import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import type { ReactNode } from "react";

import AuthGate from "@/components/AuthGate";
import { TOOLS, tileStyle } from "@/lib/tools";

type Props = {
  title: string;
  description: string;
  /** Tool slug, used to pick the icon and hue. Falls back to a neutral pane. */
  slug?: string;
  children: ReactNode;
};

export default function ToolShell({ title, description, slug, children }: Props) {
  const tool = slug ? TOOLS.find((entry) => entry.slug === slug) : undefined;
  const Icon = tool?.icon;

  return (
    <main className="mx-auto w-full max-w-3xl px-6 pb-24 pt-12">
      <Link
        href="/"
        className="btn-ghost inline-flex items-center gap-1.5 px-3 py-1.5 text-sm text-muted transition-colors hover:text-foreground"
      >
        <ArrowLeft size={14} aria-hidden />
        All tools
      </Link>

      <div className="rise mt-7 flex items-start gap-4">
        {Icon && tool && (
          <span className="tile h-14 w-14 shrink-0" style={tileStyle(tool.category)}>
            <Icon size={26} strokeWidth={2} aria-hidden />
          </span>
        )}
        <div>
          <h1 className="text-4xl font-bold tracking-tight">{title}</h1>
          <p className="mt-2 text-muted">{description}</p>
        </div>
      </div>

      <div className="mt-10">
        <AuthGate>{children}</AuthGate>
      </div>
    </main>
  );
}
