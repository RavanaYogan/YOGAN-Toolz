"use client";

import { useState } from "react";
import { CloudDownload, Search } from "lucide-react";

import CompletedState from "@/components/CompletedState";
import ToolShell from "@/components/ToolShell";
import { SubmitButton, TextInput } from "@/components/ui";
import { ApiError, youtubeDownload, youtubeInfo } from "@/lib/api";
import type { ProcessResult, YouTubeInfo } from "@/lib/api";

function formatDuration(seconds: number): string {
  if (!seconds) return "";
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  if (hours) {
    return `${hours}:${String(minutes).padStart(2, "0")}:${String(rest).padStart(2, "0")}`;
  }
  return `${minutes}:${String(rest).padStart(2, "0")}`;
}

function formatSize(bytes: number): string {
  if (!bytes) return "size unknown";
  if (bytes >= 1024 * 1024 * 1024) {
    return `~${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  }
  return `~${Math.round(bytes / (1024 * 1024))} MB`;
}

export default function YouTubeDownloadPage() {
  const [url, setUrl] = useState("");
  const [info, setInfo] = useState<YouTubeInfo | null>(null);
  const [height, setHeight] = useState<number | null>(null);
  const [looking, setLooking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ProcessResult | null>(null);

  async function fetchInfo() {
    if (!url.trim()) return;
    setError(null);
    setLooking(true);
    setInfo(null);
    setHeight(null);
    try {
      const found = await youtubeInfo(url.trim());
      setInfo(found);
      // Default to the best quality on offer, which is what the highest entry
      // is: the API returns the ladder highest first.
      setHeight(found.qualities[0]?.height ?? null);
    } catch (lookupError) {
      setError(
        lookupError instanceof ApiError
          ? lookupError.message
          : "Could not read that link. Please try again.",
      );
    } finally {
      setLooking(false);
    }
  }

  async function download() {
    if (!info || height === null) return;
    setError(null);
    setBusy(true);
    try {
      setResult(await youtubeDownload(url.trim(), height));
    } catch (downloadError) {
      setError(
        downloadError instanceof ApiError
          ? downloadError.message
          : "The download failed. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setUrl("");
    setInfo(null);
    setHeight(null);
    setResult(null);
    setError(null);
  }

  return (
    <ToolShell
      title="YouTube download"
      slug="youtube-download"
      description="Paste a link, pick a quality, and get exactly that quality."
    >
      {error && (
        <p
          role="alert"
          className="mb-6 rounded-2xl bg-red-500/12 px-4 py-3.5 text-sm text-red-200 shadow-[inset_0_0_0_1px_rgb(248_113_113/0.35)]"
        >
          {error}
        </p>
      )}

      {result ? (
        <CompletedState
          result={result}
          onReset={reset}
          previewImage={info?.thumbnail ?? null}
        />
      ) : (
        <div className="rise">
          <div className="mb-6">
            <p className="mb-2 text-sm font-medium">Video link</p>
            <div className="flex gap-2">
              <div className="flex-1">
                <TextInput
                  ariaLabel="YouTube video link"
                  value={url}
                  placeholder="https://www.youtube.com/watch?v=..."
                  onChange={setUrl}
                />
              </div>
              <button
                type="button"
                onClick={fetchInfo}
                disabled={looking || busy || !url.trim()}
                className="btn-liquid flex shrink-0 items-center gap-2 px-5 py-3 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-40"
              >
                {looking ? (
                  <span
                    aria-hidden
                    className="spin-slow h-4 w-4 rounded-full border-2 border-white/35 border-t-white"
                  />
                ) : (
                  <Search size={15} aria-hidden />
                )}
                {looking ? "Looking…" : "Look up"}
              </button>
            </div>
            <p className="mt-2 text-xs text-faint">
              YouTube links only. This tool does not fetch arbitrary URLs.
            </p>
          </div>

          {info && (
            <div className="rise">
              <div className="glass mb-6 overflow-hidden">
                {info.thumbnail && (
                  /* eslint-disable-next-line @next/next/no-img-element -- an
                     inlined data URI from our own API, not a build-time asset. */
                  <img
                    src={info.thumbnail}
                    alt={`Preview of ${info.title}`}
                    className="aspect-video w-full object-cover"
                  />
                )}
                <div className="p-4">
                  <p className="font-medium leading-snug">{info.title}</p>
                  <p className="mt-1 text-sm text-muted">
                    {[info.uploader, formatDuration(info.duration)]
                      .filter(Boolean)
                      .join(" · ")}
                  </p>
                </div>
              </div>

              <div className="mb-6">
                <p className="mb-2 text-sm font-medium">Quality</p>
                <p className="mb-2.5 -mt-1 text-xs text-faint">
                  Only the qualities this video actually has. You get the one you
                  pick, or nothing — never a quiet downgrade.
                </p>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                  {info.qualities.map((quality) => (
                    <button
                      key={quality.height}
                      type="button"
                      aria-pressed={height === quality.height}
                      onClick={() => setHeight(quality.height)}
                      className={`flex flex-col items-center gap-1 rounded-2xl px-3 py-3.5 transition-all duration-300 ${
                        height === quality.height
                          ? "bg-white/[0.1] text-foreground shadow-[inset_0_1px_0_rgb(255_255_255/0.24),inset_0_0_0_1px_rgb(255_61_110/0.5),0_14px_30px_-20px_rgb(255_61_110/0.9)]"
                          : "bg-white/[0.035] text-muted shadow-[inset_0_0_0_1px_rgb(255_255_255/0.07)] hover:bg-white/[0.07]"
                      }`}
                    >
                      <span className="text-sm font-semibold">{quality.label}</span>
                      <span className="text-[11px] tabular-nums text-faint">
                        {formatSize(quality.estimated_bytes)}
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              {busy && (
                <p className="mb-4 text-sm text-muted">
                  Fetching the video and audio streams and joining them. A long
                  or high-resolution video takes a while.
                </p>
              )}

              <SubmitButton
                label="DOWNLOAD VIDEO"
                busy={busy}
                disabled={height === null}
                onClick={download}
              />
            </div>
          )}

          {!info && !looking && (
            <div className="glass flex flex-col items-center gap-3 p-10 text-center">
              <span
                className="tile h-14 w-14"
                style={{
                  ["--tile-tint" as string]: "rgb(255 61 110 / 0.2)",
                  ["--tile-ink" as string]: "#ffc2d2",
                  ["--tile-glow" as string]: "rgb(255 61 110 / 0.55)",
                }}
              >
                <CloudDownload size={26} strokeWidth={1.9} aria-hidden />
              </span>
              <p className="text-sm text-muted">
                Paste a link above to see the video and its available qualities.
              </p>
            </div>
          )}
        </div>
      )}
    </ToolShell>
  );
}
