"use client";

import { useState } from "react";

import SingleFileTool from "@/components/SingleFileTool";
import { Field, SubmitButton } from "@/components/ui";
import { runTool } from "@/lib/api";

export default function OcrPdfPage() {
  const [force, setForce] = useState(false);
  const [deskew, setDeskew] = useState(true);

  return (
    <SingleFileTool
      title="OCR PDF"
      slug="ocr-pdf"
      description="Convert scanned PDFs into searchable and selectable documents."
      endpoint="ocr"
      onRun={runTool}
      controls={({ busy, run }) => (
        <>
          <Field label="Options">
            <div className="space-y-2">
              <label className="flex cursor-pointer items-center gap-3 rounded-2xl bg-white/[0.04] p-3.5 shadow-[inset_0_0_0_1px_rgb(255_255_255/0.07)] transition-colors hover:bg-white/[0.07]">
                <input
                  type="checkbox"
                  checked={deskew}
                  onChange={(e) => setDeskew(e.target.checked)}
                  className="accent-[var(--accent)]"
                />
                <span className="text-sm">Straighten crooked scans</span>
              </label>
              <label className="flex cursor-pointer items-center gap-3 rounded-2xl bg-white/[0.04] p-3.5 shadow-[inset_0_0_0_1px_rgb(255_255_255/0.07)] transition-colors hover:bg-white/[0.07]">
                <input
                  type="checkbox"
                  checked={force}
                  onChange={(e) => setForce(e.target.checked)}
                  className="accent-[var(--accent)]"
                />
                <span className="text-sm">
                  Force OCR
                  <span className="block text-xs text-muted">
                    Redo pages that already contain text.
                  </span>
                </span>
              </label>
            </div>
          </Field>
          <SubmitButton
            label="OCR PDF"
            busy={busy}
            onClick={() => run({ force, deskew, language: "eng" })}
          />
        </>
      )}
    />
  );
}
