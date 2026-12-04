"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { ChevronDown, Sparkles } from "lucide-react";

import AccountMenu from "@/components/AccountMenu";
import { HOSTED } from "@/lib/site";
import { DOMAINS, DOMAIN_META, TOOLS_BY_CATEGORY, tileStyle } from "@/lib/tools";
import type { Tool } from "@/lib/tools";

function MenuItem({ tool, onNavigate }: { tool: Tool; onNavigate: () => void }) {
  const Icon = tool.icon;
  const label = (
    <>
      <span
        className="tile h-7 w-7 shrink-0 rounded-[9px]"
        style={tileStyle(tool.category)}
      >
        <Icon size={14} strokeWidth={2.25} aria-hidden />
      </span>
      <span className="min-w-0 truncate text-sm">{tool.title}</span>
      {tool.isNew && (
        <span className="ml-1 shrink-0 text-[9px] font-semibold uppercase tracking-wider text-accent">
          New
        </span>
      )}
    </>
  );

  if (!tool.available) {
    return (
      <span
        aria-disabled
        title="Coming soon"
        className="flex cursor-not-allowed items-center gap-2.5 rounded-xl px-2 py-1.5 text-faint"
      >
        {label}
      </span>
    );
  }

  return (
    <Link
      href={`/${tool.slug}`}
      onClick={onNavigate}
      className="group flex items-center gap-2.5 rounded-xl px-2 py-1.5 font-medium text-foreground/85 transition-colors hover:bg-white/[0.07] hover:text-foreground"
    >
      {label}
    </Link>
  );
}

export default function Header() {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const pathname = usePathname();
  const navRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!open) return;

    function onPointerDown(event: MouseEvent) {
      if (!navRef.current?.contains(event.target as Node)) setOpen(false);
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }

    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  return (
    <div ref={navRef} className="sticky top-0 z-50 px-3 pt-3 sm:px-5 sm:pt-4">
      <header
        className={`panel-solid mx-auto flex max-w-7xl items-center gap-1 px-3 transition-all duration-500 sm:px-4 ${
          scrolled ? "h-14" : "h-16"
        }`}
      >
        <Link
          href="/"
          onClick={() => setOpen(false)}
          className="mr-1 flex shrink-0 items-center gap-2 whitespace-nowrap pl-1 text-base font-bold tracking-tight sm:mr-3 sm:text-lg"
        >
          <span
            className="tile h-8 w-8 rounded-[11px]"
            style={tileStyle("Organize PDF")}
          >
            <Sparkles size={15} strokeWidth={2.4} aria-hidden />
          </span>
          <span>
            YOGAN
            <span className="bg-gradient-to-r from-accent to-accent-2 bg-clip-text text-transparent">
              -Toolz
            </span>
          </span>
        </Link>

        {DOMAINS.map((domain) => {
          const { href, label } = DOMAIN_META[domain];
          const current = pathname === href;
          return (
            <Link
              key={domain}
              href={href}
              onClick={() => setOpen(false)}
              aria-current={current ? "page" : undefined}
              className={`hidden rounded-xl px-3 py-2 text-sm font-medium transition-colors sm:block ${
                current
                  ? "bg-white/[0.1] text-foreground"
                  : "text-foreground/75 hover:bg-white/[0.07] hover:text-foreground"
              }`}
            >
              {label}
            </Link>
          );
        })}

        <button
          type="button"
          aria-expanded={open}
          aria-haspopup="true"
          onClick={() => setOpen((value) => !value)}
          className={`flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-xl px-2.5 py-2 text-sm font-medium transition-colors sm:px-3 ${
            open
              ? "bg-white/[0.1] text-foreground"
              : "text-foreground/75 hover:bg-white/[0.07] hover:text-foreground"
          }`}
        >
          All tools
          <ChevronDown
            size={15}
            className={`transition-transform duration-300 ${open ? "rotate-180" : ""}`}
            aria-hidden
          />
        </button>

        {HOSTED ? (
          <AccountMenu />
        ) : (
          <span className="ml-auto hidden items-center gap-2 rounded-full bg-white/[0.06] px-3 py-1.5 text-[11px] font-medium text-muted shadow-[inset_0_0_0_1px_rgb(255_255_255/0.08)] md:flex">
            <span className="relative flex h-1.5 w-1.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-70" />
              <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-emerald-400" />
            </span>
            Files stay local
          </span>
        )}
      </header>

      {open && (
        <div className="mx-auto mt-2 max-w-7xl">
          <div className="panel-solid rise max-h-[calc(100dvh-6rem)] overflow-y-auto overflow-x-hidden overscroll-contain p-4 sm:p-6">
            {/* The hub links in the bar are hidden on phones, so they live here. */}
            <nav className="mb-5 grid grid-cols-2 gap-2 sm:hidden">
              {DOMAINS.map((domain) => {
                const { href, label } = DOMAIN_META[domain];
                return (
                  <Link
                    key={domain}
                    href={href}
                    onClick={() => setOpen(false)}
                    aria-current={pathname === href ? "page" : undefined}
                    className="btn-ghost px-3 py-2 text-center text-sm font-medium"
                  >
                    {label}
                  </Link>
                );
              })}
            </nav>

            {/* Columns rather than a grid: categories differ in length, and
                columns pack them without leaving holes. */}
            <div className="gap-6 sm:columns-2 lg:columns-3 xl:columns-4">
              {TOOLS_BY_CATEGORY.map(({ category, tools }) => (
                <div key={category} className="mb-6 break-inside-avoid">
                  <h2 className="mb-2 px-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-faint">
                    {category}
                  </h2>
                  <ul className="space-y-0.5">
                    {tools.map((tool) => (
                      <li key={tool.slug}>
                        <MenuItem tool={tool} onNavigate={() => setOpen(false)} />
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
