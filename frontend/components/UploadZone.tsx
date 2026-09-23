"use client";

import { useRef, useState } from "react";
import { UploadCloud } from "lucide-react";

type Props = {
  label: string;
  accept?: string;
  multiple?: boolean;
  disabled?: boolean;
  /** What the caller takes, spelled out under the button. */
  hint?: string;
  /** Pick or drop whole folders. Every file inside comes through, however deep. */
  directory?: boolean;
  /** `paths` holds each file's path inside the picked folder, or its bare name. */
  onFiles: (files: File[], paths: string[]) => void;
};

/** Walks a dropped folder. The browser hands over entries, not files. */
async function readEntry(entry: FileSystemEntry): Promise<{ file: File; path: string }[]> {
  if (entry.isFile) {
    const file = await new Promise<File>((resolve, reject) =>
      (entry as FileSystemFileEntry).file(resolve, reject),
    );
    return [{ file, path: entry.fullPath.replace(/^\//, "") }];
  }

  const reader = (entry as FileSystemDirectoryEntry).createReader();
  const children: FileSystemEntry[] = [];
  // readEntries returns at most 100 at a time; an empty batch means done.
  for (;;) {
    const batch = await new Promise<FileSystemEntry[]>((resolve, reject) =>
      reader.readEntries(resolve, reject),
    );
    if (batch.length === 0) break;
    children.push(...batch);
  }
  return (await Promise.all(children.map(readEntry))).flat();
}

export default function UploadZone({
  label,
  accept = "application/pdf",
  multiple = false,
  disabled = false,
  hint,
  directory = false,
  onFiles,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  function handleFiles(list: FileList | null) {
    if (!list || list.length === 0) return;
    const files = Array.from(list);
    onFiles(
      files,
      files.map((file) => file.webkitRelativePath || file.name),
    );
  }

  async function handleDroppedFolders(entries: FileSystemEntry[]) {
    const found = (await Promise.all(entries.map(readEntry))).flat();
    onFiles(
      found.map((item) => item.file),
      found.map((item) => item.path),
    );
  }

  return (
    <div
      onDragOver={(event) => {
        event.preventDefault();
        if (!disabled) setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        if (disabled) return;
        if (directory) {
          // Entries must be taken now: the list is emptied once the handler returns.
          const entries = Array.from(event.dataTransfer.items)
            .map((item) => item.webkitGetAsEntry())
            .filter((entry): entry is FileSystemEntry => entry !== null);
          handleDroppedFolders(entries);
        } else {
          handleFiles(event.dataTransfer.files);
        }
      }}
      className={`glass relative overflow-hidden p-12 text-center transition-colors ${
        dragging ? "bg-white/[0.06]" : ""
      } ${disabled ? "opacity-60" : ""}`}
    >
      {/* Only drawn while a file is over the pane: the target is unmistakable. */}
      <span
        aria-hidden
        className={`pointer-events-none absolute inset-3 rounded-[18px] border-2 border-dashed transition-all duration-300 ${
          dragging ? "border-accent/70 opacity-100" : "border-white/12 opacity-60"
        }`}
      />

      <div className="mb-6 flex justify-center">
        <span
          className="tile h-16 w-16"
          style={{
            ["--tile-tint" as string]: "rgb(255 61 110 / 0.22)",
            ["--tile-ink" as string]: "#ffc2d2",
            ["--tile-glow" as string]: "rgb(255 61 110 / 0.6)",
          }}
        >
          <UploadCloud size={28} strokeWidth={1.9} aria-hidden />
        </span>
      </div>

      <button
        type="button"
        disabled={disabled}
        onClick={() => inputRef.current?.click()}
        className="btn-liquid px-8 py-4 text-lg font-semibold"
      >
        {label}
      </button>

      <p className="mt-4 text-sm text-muted">
        or drop {directory ? "a folder" : multiple ? "files" : "a file"} here
      </p>
      {hint && <p className="mt-1 text-xs text-faint">{hint}</p>}

      <input
        ref={inputRef}
        type="file"
        accept={accept}
        multiple={multiple}
        // Not in React's typings, but browsers all honour it.
        {...(directory ? { webkitdirectory: "" } : {})}
        hidden
        onChange={(event) => {
          handleFiles(event.target.files);
          event.target.value = "";
        }}
      />
    </div>
  );
}
