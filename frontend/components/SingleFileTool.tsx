"use client";

import { useState } from "react";
import { AlertTriangle, FileCheck2, X } from "lucide-react";
import type { ReactNode } from "react";

import CompletedState from "@/components/CompletedState";
import ToolShell from "@/components/ToolShell";
import UploadZone from "@/components/UploadZone";
import { ApiError, uploadFile } from "@/lib/api";
import type { ProcessResult, UploadKind, UploadedFile } from "@/lib/api";

type Props = {
  title: string;
  description: string;
  /** Tool slug, so the shell can show the tool's icon and hue. */
  slug?: string;
  /** Label on the upload button before a file is chosen. */
  uploadLabel?: string;
  /** What the tool takes, spelled out under the upload button. */
  uploadHint?: string;
  accept?: string;
  kind?: UploadKind;
  /** Renders the tool's controls. Only called once a file has validated. */
  controls: (args: {
    file: UploadedFile;
    busy: boolean;
    run: (payload: Record<string, unknown>) => void;
  }) => ReactNode;
  /** Tool endpoint name, e.g. "split" for POST /api/v1/tools/split. */
  endpoint: string;
  onRun: (
    endpoint: string,
    payload: Record<string, unknown>,
  ) => Promise<ProcessResult>;
};

/** What to say about an accepted upload, which differs by what it is. */
function fileSummary(file: UploadedFile): string {
  if (file.kind === "video") {
    const seconds = Number(file.details?.duration_seconds ?? 0);
    const parts = [
      seconds ? `${seconds.toFixed(1)}s` : null,
      file.details?.resolution ?? null,
      file.details?.fps ? `${Math.round(Number(file.details.fps))} fps` : null,
    ].filter(Boolean);
    return parts.join(" · ") || "Video";
  }
  if (file.kind !== "pdf") return "Ready";
  // An encrypted PDF reports 0 pages: they cannot be counted without the
  // password. Say that rather than claim "0 pages".
  if (file.encrypted) return "Password protected";
  return `${file.page_count} ${file.page_count === 1 ? "page" : "pages"}`;
}

export default function SingleFileTool({
  title,
  description,
  slug,
  uploadLabel = "Upload your document",
  uploadHint,
  accept = "application/pdf",
  kind = "pdf",
  controls,
  endpoint,
  onRun,
}: Props) {
  const [file, setFile] = useState<UploadedFile | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ProcessResult | null>(null);

  async function handleFiles(selected: File[]) {
    setError(null);
    setBusy(true);
    try {
      setFile(await uploadFile(selected[0], kind));
    } catch (uploadError) {
      setError(
        uploadError instanceof ApiError
          ? uploadError.message
          : "Upload failed. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function run(payload: Record<string, unknown>) {
    if (!file) return;
    setError(null);
    setBusy(true);
    try {
      setResult(await onRun(endpoint, { file_id: file.file_id, ...payload }));
    } catch (runError) {
      setError(
        runError instanceof ApiError
          ? runError.message
          : "Processing failed. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setFile(null);
    setResult(null);
    setError(null);
  }

  return (
    <ToolShell title={title} description={description} slug={slug}>
      {error && (
        <div
          role="alert"
          className="mb-6 flex items-start gap-3 rounded-2xl bg-red-500/12 px-4 py-3.5 text-sm text-red-200 shadow-[inset_0_0_0_1px_rgb(248_113_113/0.35)]"
        >
          <AlertTriangle size={16} className="mt-0.5 shrink-0" aria-hidden />
          {error}
        </div>
      )}

      {result ? (
        <CompletedState result={result} onReset={reset} />
      ) : !file ? (
        <UploadZone
          label={busy ? "Uploading…" : uploadLabel}
          accept={accept}
          hint={uploadHint}
          disabled={busy}
          onFiles={handleFiles}
        />
      ) : (
        <div className="rise">
          <div className="glass mb-7 flex items-center gap-3.5 p-4">
            <span
              className="tile h-11 w-11 shrink-0"
              style={{
                ["--tile-tint" as string]: "rgb(16 231 168 / 0.18)",
                ["--tile-ink" as string]: "#9ff5d8",
                ["--tile-glow" as string]: "rgb(16 231 168 / 0.5)",
              }}
            >
              <FileCheck2 size={20} aria-hidden />
            </span>
            <div className="min-w-0">
              <p className="truncate font-medium">{file.filename}</p>
              <p className="text-sm text-muted">{fileSummary(file)}</p>
            </div>
            <button
              type="button"
              onClick={reset}
              aria-label="Choose a different file"
              title="Choose a different file"
              className="btn-ghost ml-auto flex h-9 w-9 shrink-0 items-center justify-center text-muted transition-colors hover:text-foreground"
            >
              <X size={15} aria-hidden />
            </button>
          </div>
          {controls({ file, busy, run })}
        </div>
      )}
    </ToolShell>
  );
}
