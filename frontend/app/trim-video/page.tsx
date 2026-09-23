"use client";

import { useState } from "react";

import SingleFileTool from "@/components/SingleFileTool";
import { Field, Slider, SubmitButton } from "@/components/ui";
import { runTool } from "@/lib/api";
import type { UploadedFile } from "@/lib/api";

function Controls({
  file,
  busy,
  run,
}: {
  file: UploadedFile;
  busy: boolean;
  run: (payload: Record<string, unknown>) => void;
}) {
  const sourceSeconds = Number(file.details?.duration_seconds ?? 0);
  const [start, setStart] = useState(0);
  const [length, setLength] = useState(
    Number(Math.min(sourceSeconds || 5, 5).toFixed(1)),
  );

  const maxStart = Math.max(sourceSeconds - 0.5, 0);
  const maxLength = sourceSeconds ? Math.max(sourceSeconds - start, 0.1) : 3600;
  const clip = Math.min(length, maxLength);

  return (
    <>
      <Field
        label="Trim"
        hint={sourceSeconds ? `Source is ${sourceSeconds.toFixed(1)}s long.` : undefined}
      >
        <div className="space-y-2">
          <Slider
            ariaLabel="Start time in seconds"
            value={start}
            min={0}
            max={Number(maxStart.toFixed(1)) || 0.5}
            step={0.1}
            suffix="s in"
            onChange={(next) => setStart(Number(next.toFixed(1)))}
          />
          <Slider
            ariaLabel="Clip length in seconds"
            value={clip}
            min={0.1}
            max={Number(maxLength.toFixed(1))}
            step={0.1}
            suffix="s long"
            onChange={(next) => setLength(Number(next.toFixed(1)))}
          />
        </div>
      </Field>

      <SubmitButton
        label="TRIM VIDEO"
        busy={busy}
        onClick={() => run({ start, duration: clip })}
      />
    </>
  );
}

export default function TrimVideoPage() {
  return (
    <SingleFileTool
      title="Trim video"
      slug="trim-video"
      description="Cut a clip down to the part you want, frame-accurate."
      endpoint="trim-video"
      kind="video"
      accept="video/*"
      uploadLabel="Upload your video"
      uploadHint="MP4, MOV, WEBM, MKV, AVI and anything else ffmpeg reads. Up to 100 MB."
      onRun={runTool}
      controls={({ file, busy, run }) => (
        <Controls key={file.file_id} file={file} busy={busy} run={run} />
      )}
    />
  );
}
