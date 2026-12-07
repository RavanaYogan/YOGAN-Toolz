import { HUB_DOODLES } from "@/components/Doodles";
import type { DoodleIcon } from "@/components/Doodles";

import { HOSTED } from "@/lib/site";
import { DOMAIN_META } from "@/lib/tools";
import type { Domain } from "@/lib/tools";

/** Icon and hue per hub, matching the tone of the tools each one holds. */
export const DOMAIN_LOOK: Record<
  Domain,
  { icon: DoodleIcon; tint: string; ink: string; glow: string }
> = {
  pdf: {
    icon: HUB_DOODLES.pdf,
    tint: "#ede9fe",
    ink: "#6d28d9",
    glow: "#c4b5fd",
  },
  image: {
    icon: HUB_DOODLES.image,
    tint: "#e0f2fe",
    ink: "#0369a1",
    glow: "#7dd3fc",
  },
  video: {
    icon: HUB_DOODLES.video,
    tint: "#fce7f3",
    ink: "#be185d",
    glow: "#f9a8d4",
  },
  audio: {
    icon: HUB_DOODLES.audio,
    tint: "#ffedd5",
    ink: "#c2410c",
    glow: "#fdba74",
  },
  files: {
    icon: HUB_DOODLES.files,
    tint: "#f1f5f9",
    ink: "#334155",
    glow: "#cbd5e1",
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
        <Icon size={48} aria-hidden />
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
