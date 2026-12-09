import { HUB_DOODLES } from "@/components/Doodles";
import type { DoodleIcon } from "@/components/Doodles";

import { HOSTED } from "@/lib/site";
import { DOMAIN_META } from "@/lib/tools";
import type { Domain } from "@/lib/tools";

/** The hand-drawn mark for each hub. */
export const DOMAIN_ICONS: Record<Domain, DoodleIcon> = HUB_DOODLES;

/** The masthead every hub page opens with. */
export default function HubHeader({
  domain,
  count,
}: {
  domain: Domain;
  count: number;
}) {
  const { title, blurb } = DOMAIN_META[domain];
  const Icon = DOMAIN_ICONS[domain];

  return (
    <div className="rise group flex items-start gap-5">
      <span className="tile h-16 w-16 shrink-0">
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
