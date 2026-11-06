import Link from "next/link";
import { ArrowUpRight, Cpu, ShieldCheck, Zap } from "lucide-react";

import SystemMonitor from "@/components/SystemMonitor";
import { DOMAIN_LOOK, domainTileStyle } from "@/components/HubHeader";
import { DOMAINS, DOMAIN_META, TOOLS, toolsInDomain } from "@/lib/tools";

const PROMISES = [
  { icon: ShieldCheck, label: "Your files never leave" },
  { icon: Cpu, label: "Real libraries, not a wrapper" },
  { icon: Zap, label: "Output checked before you get it" },
];

/** One pane per hub. The whole catalog is two clicks from here. */
function HubCard({ domain }: { domain: (typeof DOMAINS)[number] }) {
  const { href, title, blurb } = DOMAIN_META[domain];
  const look = DOMAIN_LOOK[domain];
  const Icon = look.icon;
  const count = toolsInDomain(domain).length;

  return (
    <Link
      href={href}
      className="glass card-lift group relative flex h-full flex-col overflow-hidden p-6"
    >
      <span
        className="tile relative z-10 h-14 w-14"
        style={domainTileStyle(domain)}
      >
        <Icon size={26} strokeWidth={1.9} aria-hidden />
      </span>

      <h2 className="relative z-10 mt-6 flex items-center gap-1.5 text-lg font-semibold tracking-tight">
        {title}
        <ArrowUpRight
          size={16}
          aria-hidden
          className="-translate-x-1 opacity-0 transition-all duration-300 group-hover:translate-x-0 group-hover:opacity-70"
        />
      </h2>
      <p className="relative z-10 mt-1.5 text-sm leading-relaxed text-foreground/72">
        {blurb}
      </p>
      <p className="relative z-10 mt-4 text-xs font-medium uppercase tracking-[0.14em] text-faint">
        {count} {count === 1 ? "tool" : "tools"}
      </p>
    </Link>
  );
}

export default function Home() {
  return (
    <div className="relative">
      {/* Pinned to the page corner with the same gap on top and right when there
          is room beside the hero; above it, right aligned, on narrower screens. */}
      <div className="rise mx-auto flex max-w-7xl justify-end px-6 pt-8 2xl:absolute 2xl:right-6 2xl:top-6 2xl:mx-0 2xl:max-w-none 2xl:p-0">
        <SystemMonitor />
      </div>

      <main className="mx-auto w-full max-w-7xl px-6 pb-20 pt-8 sm:pt-12 2xl:pt-24">
        <div className="rise text-center">
          <span className="glass inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-xs font-medium text-muted">
            <span className="h-1.5 w-1.5 rounded-full bg-accent" />
            {TOOLS.filter((tool) => tool.available).length} tools, all working
            end-to-end
          </span>

          <h1 className="mt-7 text-5xl font-bold leading-[1.05] tracking-tight sm:text-7xl">
            Time to modify
            <br />
            <span className="text-accent">your documents</span>
          </h1>

          <p className="mx-auto mt-6 max-w-2xl text-balance text-lg leading-relaxed text-muted">
            Merge, split, compress, convert, rotate, unlock and watermark PDFs — and
            turn a video into a looping GIF — in a few clicks.
          </p>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-2.5">
            {PROMISES.map(({ icon: Icon, label }) => (
              <span
                key={label}
                className="glass flex items-center gap-2 rounded-full px-3.5 py-2 text-xs font-medium text-muted"
              >
                <Icon size={14} className="text-accent-3" aria-hidden />
                {label}
              </span>
            ))}
          </div>
        </div>

        <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {DOMAINS.map((domain, index) => (
            <div
              key={domain}
              className="rise h-full"
              style={{ animationDelay: `${index * 70}ms` }}
            >
              <HubCard domain={domain} />
            </div>
          ))}
        </div>

        {/* No grid here. Every tool lives on the hub for the file you bring it,
            and the front page is the choice between them. */}
        <p className="mt-10 text-center text-sm text-faint">
          Every tool processes your files locally. Pick a hub, or open{" "}
          <span className="text-muted">All tools</span> in the bar for the full list.
        </p>
      </main>
    </div>
  );
}
