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
  onFiles: (files: File[]) => void;
};

export default function UploadZone({
  label,
  accept = "application/pdf",
  multiple = false,
  disabled = false,
  hint,
  onFiles,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const zoneRef = useRef<HTMLDivElement>(null);
  const [dragging, setDragging] = useState(false);

  function handleFiles(list: FileList | null) {
    if (!list || list.length === 0) return;
    onFiles(Array.from(list));
  }

  /** Light follows the pointer across the pane, as on the tool cards. */
  function track(event: React.PointerEvent<HTMLDivElement>) {
    const zone = zoneRef.current;
    if (!zone) return;
    const box = zone.getBoundingClientRect();
    zone.style.setProperty("--mx", `${event.clientX - box.left}px`);
    zone.style.setProperty("--my", `${event.clientY - box.top}px`);
    zone.style.setProperty("--spec", "1");
  }

  return (
    <div
      ref={zoneRef}
      onPointerMove={track}
      onPointerLeave={() => zoneRef.current?.style.setProperty("--spec", "0")}
      onDragOver={(event) => {
        event.preventDefault();
        if (!disabled) setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        if (!disabled) handleFiles(event.dataTransfer.files);
      }}
      className={`glass glass-spec glass-refract relative overflow-hidden p-12 text-center transition-all duration-500 ${
        dragging ? "scale-[1.01] bg-white/[0.12]" : ""
      } ${disabled ? "opacity-60" : ""}`}
    >
      <span className="spec-layer" aria-hidden />

      {/* Only drawn while a file is over the pane: the target is unmistakable. */}
      <span
        aria-hidden
        className={`pointer-events-none absolute inset-3 rounded-[18px] border-2 border-dashed transition-all duration-300 ${
          dragging ? "border-accent/70 opacity-100" : "border-white/12 opacity-60"
        }`}
      />

      <div className="mb-6 flex justify-center">
        <span
          className={`tile h-16 w-16 ${dragging ? "pulse-ring" : ""}`}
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
        or drop {multiple ? "files" : "a file"} here
      </p>
      {hint && <p className="mt-1 text-xs text-faint">{hint}</p>}

      <input
        ref={inputRef}
        type="file"
        accept={accept}
        multiple={multiple}
        hidden
        onChange={(event) => {
          handleFiles(event.target.files);
          event.target.value = "";
        }}
      />
    </div>
  );
}
