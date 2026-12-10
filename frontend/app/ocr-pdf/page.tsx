"use client";

import { useState } from "react";

import SingleFileTool from "@/components/SingleFileTool";
import { Field, SubmitButton, Toggle } from "@/components/ui";
import { runTool } from "@/lib/api";

export default function OcrPdfPage() {
  const [skipTextPages, setSkipTextPages] = useState(true);

  return (
    <SingleFileTool
      title="OCR PDF"
      slug="ocr-pdf"
      description="Make a scanned PDF searchable. Your pages stay exactly as they look."
      endpoint="ocr-pdf"
      onRun={runTool}
      controls={({ busy, run }) => (
        <>
          <p className="mb-6 text-sm text-muted">
            We read the text on each scanned page and lay it invisibly over the
            scan, so you can search, select and copy it. The scan itself is not
            changed. Expect a few seconds per page.
          </p>
          <Field label="Pages">
            <Toggle
              checked={skipTextPages}
              label="Skip pages that already have text"
              hint="Leaves born-digital pages as they are. Turn off to read every page."
              onChange={setSkipTextPages}
            />
          </Field>
          <p className="mb-6 text-xs text-faint">
            Recognition is tuned for printed English and other Latin-script text.
            Handwriting and other scripts will not come out well.
          </p>
          <SubmitButton
            label="OCR PDF"
            busy={busy}
            onClick={() => run({ skip_text_pages: skipTextPages })}
          />
        </>
      )}
    />
  );
}
