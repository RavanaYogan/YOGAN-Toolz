"use client";

import { useState } from "react";

import CompletedState from "@/components/CompletedState";
import ToolShell from "@/components/ToolShell";
import UploadZone from "@/components/UploadZone";
import { ApiError, folderToZip, uploadFile } from "@/lib/api";
import type { ProcessResult } from "@/lib/api";

/** Uploads in flight at once. Enough to keep the pipe full without flooding it. */
const CONCURRENCY = 4;

/** The picked folder's own name, when everything sits under one. */
function archiveName(paths: string[]): string {
  const roots = new Set(paths.map((path) => path.split("/")[0]));
  return roots.size === 1 && paths[0].includes("/") ? [...roots][0] : "folder";
}

export default function FolderToZipPage() {
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(
    null,
  );
  const [zipping, setZipping] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ProcessResult | null>(null);

  async function handleFolder(files: File[], paths: string[]) {
    setError(null);
    if (files.length === 0) {
      setError("That folder has no files in it.");
      return;
    }

    const entries: { file_id: string; path: string }[] = new Array(files.length);
    let next = 0;
    let done = 0;
    let failed = false;
    setProgress({ done, total: files.length });

    async function worker() {
      while (!failed && next < files.length) {
        const index = next++;
        try {
          const uploaded = await uploadFile(files[index], "any");
          entries[index] = { file_id: uploaded.file_id, path: paths[index] };
        } catch (uploadError) {
          failed = true;
          throw uploadError;
        }
        done += 1;
        setProgress({ done, total: files.length });
      }
    }

    try {
      await Promise.all(
        Array.from({ length: Math.min(CONCURRENCY, files.length) }, worker),
      );
      setZipping(true);
      setResult(await folderToZip(entries, archiveName(paths)));
    } catch (zipError) {
      setError(
        zipError instanceof ApiError
          ? zipError.message
          : "Zipping failed. Please try again.",
      );
    } finally {
      setProgress(null);
      setZipping(false);
    }
  }

  function reset() {
    setResult(null);
    setError(null);
  }

  const busy = progress !== null;
  const label = zipping
    ? "Zipping…"
    : progress
      ? `Uploading ${progress.done} / ${progress.total}…`
      : "Choose a folder";

  return (
    <ToolShell
      title="Folder to ZIP"
      slug="folder-to-zip"
      description="Zip a whole folder, subfolders included, with no size limit."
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
        <CompletedState result={result} onReset={reset} />
      ) : (
        <UploadZone
          label={label}
          accept="*/*"
          directory
          disabled={busy}
          hint="Every file inside is kept at its place in the folder. Empty subfolders are left out."
          onFiles={handleFolder}
        />
      )}
    </ToolShell>
  );
}
