import { FileText, Film, FolderArchive, ImageIcon } from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { HOSTED } from "@/lib/site";
import { DOMAIN_META } from "@/lib/tools";
import type { Domain } from "@/lib/tools";

/** Icon and hue per hub, matching the tone of the tools each one holds. */
export const DOMAIN_LOOK: Record<
  Domain,
  { icon: LucideIcon; tint: string; ink: string; glow: string }
> = {
  pdf: {
    icon: FileText,
    tint: "rgb(255 61 110 / 0.20)",
    ink: "#ffb3c6",
    glow: "rgb(255 61 110 / 0.55)",
  },
  image: {
    icon: ImageIcon,
    tint: "rgb(56 189 248 / 0.20)",
    ink: "#b6e6ff",
    glow: "rgb(56 189 248 / 0.55)",
  },
  video: {
    icon: Film,
    tint: "rgb(139 92 246 / 0.22)",
    ink: "#dcc9ff",
    glow: "rgb(139 92 246 / 0.6)",
  },
  files: {
    icon: FolderArchive,
    tint: "rgb(250 204 21 / 0.20)",
    ink: "#fde68a",
    glow: "rgb(250 204 21 / 0.5)",
  },
};

export function domainTileStyle(domain: Domain) {
  const { tint, ink, glow } = DOMAIN_LOOK[domain];
  return {
    ["--tile-tint" as string]: tint,
    ["--tile-ink" as string]: ink,
    ["--tile-glow" as string]: glow,
  } as React.CSSProperties;
}

/** The masthead every hub page opens with. */
export default function HubHeader({
  domain,
  count,
}: {
  domain: Domain;
  count: number;
}) {
  const { title, blurb } = DOMAIN_META[domain];
  const Icon = DOMAIN_LOOK[domain].icon;

  return (
    <div className="rise group flex items-start gap-5">
      <span className="tile h-16 w-16 shrink-0" style={domainTileStyle(domain)}>
        <Icon size={30} strokeWidth={1.9} aria-hidden />
      </span>
      <div>
        <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">{title}</h1>
        <p className="mt-2.5 max-w-xl text-muted">{blurb}</p>
        <p className="mt-1 text-sm text-faint">
          {count} {count === 1 ? "tool" : "tools"}, {HOSTED ? "free and private to your account" : "all running on this machine"}.
        </p>
      </div>
    </div>
  );
}
