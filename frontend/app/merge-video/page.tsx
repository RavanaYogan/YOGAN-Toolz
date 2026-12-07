"use client";

import { useRef, useState } from "react";

import CompletedState from "@/components/CompletedState";
import ToolShell from "@/components/ToolShell";
import UploadZone from "@/components/UploadZone";
import { ApiError, mergeVideos, uploadFile } from "@/lib/api";
import type { ProcessResult, UploadedFile } from "@/lib/api";

const MIN_FILES = 2;

function clipSummary(file: UploadedFile): string {
  const seconds = Number(file.details?.duration_seconds ?? 0);
  const parts = [
    seconds ? `${seconds.toFixed(1)}s` : null,
    file.details?.resolution ?? null,
  ].filter(Boolean);
  return parts.join(" · ") || "Video";
}

export default function MergeVideoPage() {
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ProcessResult | null>(null);
  const addMoreRef = useRef<HTMLInputElement>(null);
  const dragIndex = useRef<number | null>(null);

  async function handleFiles(selected: File[]) {
    setError(null);
    setBusy(true);
    try {
      const uploaded = await Promise.all(
        selected.map((file) => uploadFile(file, "video")),
      );
      setFiles((current) => [...current, ...uploaded]);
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

  async function handleMerge() {
    setError(null);
    setBusy(true);
    try {
      setResult(await mergeVideos(files.map((file) => file.file_id)));
    } catch (mergeError) {
      setError(
        mergeError instanceof ApiError
          ? mergeError.message
          : "Merge failed. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  function move(from: number, to: number) {
    if (to < 0 || to >= files.length) return;
    setFiles((current) => {
      const next = [...current];
      const [moved] = next.splice(from, 1);
      next.splice(to, 0, moved);
      return next;
    });
  }

  function reset() {
    setFiles([]);
    setResult(null);
    setError(null);
  }

  const totalSeconds = files.reduce(
    (sum, file) => sum + Number(file.details?.duration_seconds ?? 0),
    0,
  );

  return (
    <ToolShell
      title="Merge video"
      slug="merge-video"
      description="Splice multiple clips into one, in the order you choose."
    >
      {error && (
        <p
          role="alert"
          className="mb-6 rounded-2xl bg-red-500/12 px-4 py-3.5 text-sm text-red-700 dark:text-red-200 shadow-[inset_0_0_0_1px_rgb(248_113_113/0.35)]"
        >
          {error}
        </p>
      )}

      {result ? (
        <CompletedState result={result} onReset={reset} />
      ) : files.length === 0 ? (
        <UploadZone
          label={busy ? "Uploading…" : "Upload your videos"}
          accept="video/*"
          multiple
          disabled={busy}
          onFiles={handleFiles}
        />
      ) : (
        <div>
          <p className="mb-4 text-sm text-muted">
            {files.length} clips · {totalSeconds.toFixed(1)}s total
          </p>

          <ul className="space-y-2">
            {files.map((file, index) => (
              <li
                key={file.file_id}
                draggable
                onDragStart={() => (dragIndex.current = index)}
                onDragOver={(event) => event.preventDefault()}
                onDrop={() => {
                  if (dragIndex.current !== null) move(dragIndex.current, index);
                  dragIndex.current = null;
                }}
                className="glass glass-hover flex cursor-grab items-center gap-4 p-4 active:cursor-grabbing"
              >
                <span className="w-6 text-sm text-faint">{index + 1}</span>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">{file.filename}</p>
                  <p className="text-sm text-muted">{clipSummary(file)}</p>
                </div>
                <button
                  type="button"
                  aria-label={`Move ${file.filename} up`}
                  disabled={index === 0}
                  onClick={() => move(index, index - 1)}
                  className="px-2 text-lg disabled:opacity-25"
                >
                  ↑
                </button>
                <button
                  type="button"
                  aria-label={`Move ${file.filename} down`}
                  disabled={index === files.length - 1}
                  onClick={() => move(index, index + 1)}
                  className="px-2 text-lg disabled:opacity-25"
                >
                  ↓
                </button>
                <button
                  type="button"
                  aria-label={`Remove ${file.filename}`}
                  onClick={() =>
                    setFiles((current) =>
                      current.filter((item) => item.file_id !== file.file_id),
                    )
                  }
                  className="px-2 text-faint transition-colors hover:text-accent"
                >
                  ✕
                </button>
              </li>
            ))}
          </ul>

          <button
            type="button"
            onClick={() => addMoreRef.current?.click()}
            className="mt-4 text-sm text-accent transition-opacity hover:opacity-75"
          >
            + Add another video
          </button>
          <input
            ref={addMoreRef}
            type="file"
            accept="video/*"
            multiple
            hidden
            onChange={(event) => {
              handleFiles(Array.from(event.target.files ?? []));
              event.target.value = "";
            }}
          />

          <button
            type="button"
            onClick={handleMerge}
            disabled={busy || files.length < MIN_FILES}
            className="mt-8 w-full rounded-lg bg-accent px-8 py-4 text-lg font-semibold text-white transition-colors hover:bg-accent-strong disabled:cursor-not-allowed disabled:opacity-40"
          >
            {busy ? "Merging…" : "MERGE VIDEO"}
          </button>
          {files.length < MIN_FILES && (
            <p className="mt-3 text-center text-sm text-muted">
              Add at least one more video to merge.
            </p>
          )}
        </div>
      )}
    </ToolShell>
  );
}
