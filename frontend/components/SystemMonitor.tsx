"use client";

import { useEffect, useState } from "react";
import { Activity } from "lucide-react";

import { systemStats } from "@/lib/api";
import type { GpuStat, SystemStats, UsageStat } from "@/lib/api";

const REFRESH_MS = 2000;

function formatBytes(bytes: number): string {
  const units = ["B", "KB", "MB", "GB", "TB"];
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${value.toFixed(value >= 100 || unit === 0 ? 0 : 1)} ${units[unit]}`;
}

function formatUptime(seconds: number): string {
  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  if (days > 0) return `${days}d ${hours}h`;
  return hours > 0 ? `${hours}h ${minutes}m` : `${minutes}m`;
}

/** Cool by default; the accent takes over as a resource runs out. */
function barColor(percent: number): string {
  if (percent >= 90) return "var(--accent)";
  if (percent >= 70) return "#facc15";
  return "var(--accent-3)";
}

function Meter({
  label,
  percent,
  detail,
}: {
  label: string;
  percent: number;
  detail: string;
}) {
  return (
    <div>
      <div className="flex items-baseline justify-between text-xs">
        <span className="font-medium text-muted">{label}</span>
        <span className="tabular-nums text-foreground">{percent.toFixed(0)}%</span>
      </div>
      <div
        role="progressbar"
        aria-label={label}
        aria-valuenow={Math.round(percent)}
        aria-valuemin={0}
        aria-valuemax={100}
        className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/[0.08]"
      >
        <div
          className="h-full rounded-full transition-[width] duration-500"
          style={{ width: `${Math.min(percent, 100)}%`, background: barColor(percent) }}
        />
      </div>
      <p className="mt-1 text-[11px] tabular-nums text-faint">{detail}</p>
    </div>
  );
}

function usageDetail({ used_bytes, total_bytes }: UsageStat): string {
  return `${formatBytes(used_bytes)} of ${formatBytes(total_bytes)}`;
}

function gpuDetail({ name, memory, clock_mhz, temperature_c }: GpuStat): string {
  return [
    name,
    memory && usageDetail(memory),
    clock_mhz && `${clock_mhz} MHz`,
    temperature_c !== null && `${temperature_c.toFixed(0)}°C`,
  ]
    .filter(Boolean)
    .join(" · ");
}

/** Live host usage, polled from the backend while the tab is visible. */
export default function SystemMonitor() {
  const [stats, setStats] = useState<SystemStats | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function refresh() {
      if (document.hidden) return;
      try {
        const latest = await systemStats();
        if (cancelled) return;
        setStats(latest);
        setOffline(false);
      } catch {
        if (!cancelled) setOffline(true);
      }
    }

    refresh();
    const timer = setInterval(refresh, REFRESH_MS);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, []);

  return (
    <aside aria-label="System usage" className="glass w-full p-5 text-left sm:w-80">
      <div className="mb-3 flex items-center justify-between">
        <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted">
          <Activity size={14} className="text-accent-3" aria-hidden />
          System
        </span>
        <span
          className={`h-1.5 w-1.5 rounded-full ${offline ? "bg-accent" : "bg-emerald-400"}`}
          title={offline ? "Backend unreachable" : "Live"}
        />
      </div>

      {stats ? (
        <div className="space-y-3.5">
          <Meter
            label="CPU"
            percent={stats.cpu_percent}
            detail={`${stats.cpu_cores} cores${
              stats.load_average ? ` · load ${stats.load_average[0].toFixed(2)}` : ""
            }`}
          />
          {stats.gpu && stats.gpu.percent !== null && (
            <Meter
              label="GPU"
              percent={stats.gpu.percent}
              detail={gpuDetail(stats.gpu)}
            />
          )}
          <Meter
            label="RAM"
            percent={stats.memory.percent}
            detail={usageDetail(stats.memory)}
          />
          {stats.swap.total_bytes > 0 && (
            <Meter
              label="Swap"
              percent={stats.swap.percent}
              detail={usageDetail(stats.swap)}
            />
          )}
          <Meter
            label="Storage"
            percent={stats.disk.percent}
            detail={usageDetail(stats.disk)}
          />
          <p className="flex justify-between border-t border-white/[0.08] pt-3 text-[11px] tabular-nums text-faint">
            <span>
              {stats.temperature_c !== null ? `${stats.temperature_c.toFixed(0)}°C` : "no sensor"}
            </span>
            <span>up {formatUptime(stats.uptime_seconds)}</span>
          </p>
        </div>
      ) : (
        <p className="text-xs text-faint">
          {offline ? "Backend unreachable." : "Reading…"}
        </p>
      )}
    </aside>
  );
}
