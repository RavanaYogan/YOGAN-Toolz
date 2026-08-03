"use client";

import Link from "next/link";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { ArrowUpRight } from "lucide-react";

import { CATEGORIES, CATEGORY_TINTS, TOOLS, tileStyle, toolsInDomain } from "@/lib/tools";
import type { Category, Domain, Tool } from "@/lib/tools";

type Filter = Category | "All";

function ToolCard({ tool }: { tool: Tool }) {
  const Icon = tool.icon;
  const tint = CATEGORY_TINTS[tool.category];

  const body = (
    <>
      {/* Both light sources sit in the bottom-right corner, clear of the text. */}
      <span aria-hidden className="corner-glow" style={{ background: tint.glow }} />
      <span aria-hidden className="shine-corner" />

      {tool.isNew && (
        <span className="absolute right-4 top-4 z-10 rounded-full bg-gradient-to-r from-accent to-accent-2 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white shadow-[0_6px_16px_-6px_rgb(255_61_110/0.9)]">
          New
        </span>
      )}
      {!tool.available && !tool.isNew && (
        <span className="absolute right-4 top-4 z-10 rounded-full bg-white/[0.07] px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-faint">
          Soon
        </span>
      )}

      <span className="tile relative z-10 h-12 w-12" style={tileStyle(tool.category)}>
        <Icon size={22} strokeWidth={2} aria-hidden />
      </span>

      <h3 className="relative z-10 mt-6 flex items-center gap-1.5 font-semibold tracking-tight">
        {tool.title}
        {tool.available && (
          <ArrowUpRight
            size={15}
            aria-hidden
            className="-translate-x-1 opacity-0 transition-all duration-300 group-hover:translate-x-0 group-hover:opacity-70"
          />
        )}
      </h3>
      {/* Held above the corner light, and lighter than the usual muted text:
          a description on clear glass needs the contrast back. */}
      <p className="relative z-10 mt-1.5 text-sm leading-relaxed text-foreground/72">
        {tool.description}
      </p>
    </>
  );

  const shared = "glass card-glass group relative overflow-hidden";

  if (!tool.available) {
    return (
      <div
        aria-disabled
        title="Coming soon"
        className={`${shared} h-full cursor-not-allowed p-6 opacity-55`}
      >
        {body}
      </div>
    );
  }

  return (
    <div className={`${shared} card-lift h-full`}>
      <Link href={`/${tool.slug}`} className="flex h-full flex-col p-6">
        {body}
      </Link>
    </div>
  );
}

/** Pill filter whose selection slides between options instead of blinking. */
function Segmented({
  options,
  value,
  onChange,
}: {
  options: Filter[];
  value: Filter;
  onChange: (value: Filter) => void;
}) {
  const trackRef = useRef<HTMLDivElement>(null);
  const buttonsRef = useRef<(HTMLButtonElement | null)[]>([]);
  const [thumb, setThumb] = useState({ x: 0, width: 0, height: 0, ready: false });

  const measure = useCallback(() => {
    const track = trackRef.current;
    const active = buttonsRef.current[options.indexOf(value)];
    if (!track || !active) return;

    const trackBox = track.getBoundingClientRect();
    const activeBox = active.getBoundingClientRect();
    setThumb({
      x: activeBox.left - trackBox.left,
      width: activeBox.width,
      height: activeBox.height,
      ready: true,
    });
  }, [options, value]);

  useLayoutEffect(measure, [measure]);

  useEffect(() => {
    // The pills wrap on narrow viewports, so the thumb has to be re-measured.
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [measure]);

  return (
    <div ref={trackRef} className="glass segmented mx-auto w-fit max-w-full">
      <span
        aria-hidden
        className="segmented-thumb"
        style={{
          transform: `translateX(${thumb.x}px)`,
          width: thumb.width,
          height: thumb.height,
          opacity: thumb.ready ? 1 : 0,
        }}
      />
      {options.map((option, index) => (
        <button
          key={option}
          ref={(node) => {
            buttonsRef.current[index] = node;
          }}
          type="button"
          aria-pressed={value === option}
          onClick={() => onChange(option)}
          className={`relative z-10 rounded-full px-4 py-2 text-sm font-medium transition-colors duration-300 ${
            value === option ? "text-foreground" : "text-muted hover:text-foreground"
          }`}
        >
          {option}
        </button>
      ))}
    </div>
  );
}

/**
 * Takes a domain name rather than the tools themselves: a Tool carries its icon
 * component, and a React component cannot cross the server/client boundary as a
 * prop. The client resolves the list from the shared registry instead.
 */
export default function ToolGrid({ domain }: { domain?: Domain }) {
  const tools = domain ? toolsInDomain(domain) : TOOLS;
  const [filter, setFilter] = useState<Filter>("All");

  // Only the categories present in this set: a hub with three tools should not
  // offer six filters that mostly empty the grid.
  const present = CATEGORIES.filter((category) =>
    tools.some((tool) => tool.category === category),
  );
  const options: Filter[] = ["All", ...present];
  const active = options.includes(filter) ? filter : "All";
  const visible =
    active === "All" ? tools : tools.filter((tool) => tool.category === active);

  return (
    <>
      {present.length > 1 && (
        <div className="mt-10">
          <Segmented options={options} value={active} onChange={setFilter} />
        </div>
      )}

      <div
        // Remounting on filter change replays the entrance, so a switch reads
        // as the set being rebuilt rather than items silently disappearing.
        key={active}
        className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
      >
        {visible.map((tool, index) => (
          <div
            key={tool.slug}
            className="rise h-full"
            // Staggered by CSS, not by an observer: the cards are the page, and
            // they must not depend on an intersection callback to be visible.
            style={{ animationDelay: `${Math.min(index, 10) * 45}ms` }}
          >
            <ToolCard tool={tool} />
          </div>
        ))}
      </div>
    </>
  );
}
