import { Check, Download, RotateCcw } from "lucide-react";

import { downloadUrl, previewUrl } from "@/lib/api";
import type { ProcessResult } from "@/lib/api";

type Props = {
  result: ProcessResult;
  onReset: () => void;
};

const PREVIEWABLE = [".gif", ".jpg", ".jpeg", ".png", ".webp"];

function summarise(result: ProcessResult): string {
  if (result.file_count !== null) {
    return `${result.file_count} ${result.file_count === 1 ? "file" : "files"} in a ZIP`;
  }
  // An encrypted result reports 0 pages — they cannot be counted without the
  // password. Say nothing rather than claim "0 pages"; details carry the truth.
  if (result.page_count) {
    return `${result.page_count} ${result.page_count === 1 ? "page" : "pages"}`;
  }
  return "";
}

export default function CompletedState({ result, onReset }: Props) {
  const summary = summarise(result);
  const details = Object.entries(result.details ?? {});
  const name = result.filename.toLowerCase();
  const previewable = PREVIEWABLE.some((suffix) => name.endsWith(suffix));

  return (
    <div className="glass glass-refract rise overflow-hidden p-10 text-center">
      <span
        aria-hidden
        className="pointer-events-none absolute -top-16 left-1/2 h-48 w-72 -translate-x-1/2 rounded-full bg-emerald-400/25 blur-3xl"
      />

      <div className="mb-6 flex justify-center">
        <span
          className="tile h-16 w-16"
          style={{
            ["--tile-tint" as string]: "rgb(16 231 168 / 0.22)",
            ["--tile-ink" as string]: "#a7f7dd",
            ["--tile-glow" as string]: "rgb(16 231 168 / 0.6)",
          }}
        >
          <Check size={30} strokeWidth={2.6} aria-hidden />
        </span>
      </div>

      <h2 className="text-2xl font-semibold tracking-tight">Processing complete</h2>
      <p className="mt-2 text-sm text-muted">
        {result.filename}
        {summary && ` · ${summary}`}
      </p>

      {/* An image result is worth showing: it is the whole point of the tool. */}
      {previewable && (
        <div className="mx-auto mt-7 max-w-sm overflow-hidden rounded-2xl bg-[repeating-conic-gradient(rgb(255_255_255/0.06)_0%_25%,transparent_0%_50%)] bg-[length:18px_18px] p-2 shadow-[inset_0_0_0_1px_rgb(255_255_255/0.1)]">
          {/* eslint-disable-next-line @next/next/no-img-element -- a local blob
              from the API, not a build-time asset next/image can optimise. */}
          <img
            src={previewUrl(result.result_id)}
            alt={`Preview of ${result.filename}`}
            className="mx-auto max-h-72 w-auto rounded-xl"
          />
        </div>
      )}

      {details.length > 0 && (
        <dl className="mx-auto mt-7 max-w-xs space-y-2 text-sm">
          {details.map(([label, value]) => (
            <div
              key={label}
              className="flex justify-between gap-4 rounded-xl bg-white/[0.04] px-3.5 py-2 shadow-[inset_0_0_0_1px_rgb(255_255_255/0.06)]"
            >
              <dt className="text-muted">{label}</dt>
              <dd className="font-medium tabular-nums">{value}</dd>
            </div>
          ))}
        </dl>
      )}

      <div className="mt-8 flex flex-col items-center gap-3">
        <a
          href={downloadUrl(result.result_id)}
          className="btn-liquid flex w-full max-w-xs items-center justify-center gap-2 px-8 py-4 font-semibold"
        >
          <Download size={18} aria-hidden />
          Download result
        </a>
        <button
          type="button"
          onClick={onReset}
          className="btn-ghost inline-flex items-center gap-1.5 px-4 py-2 text-sm text-muted transition-colors hover:text-foreground"
        >
          <RotateCcw size={13} aria-hidden />
          Process another file
        </button>
      </div>
    </div>
  );
}
