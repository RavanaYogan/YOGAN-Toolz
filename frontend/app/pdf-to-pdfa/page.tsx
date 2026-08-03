"use client";

import { useState } from "react";

import SingleFileTool from "@/components/SingleFileTool";
import { Field, RadioRow, SubmitButton } from "@/components/ui";
import { runTool } from "@/lib/api";

type Variant = "pdfa-1" | "pdfa-2" | "pdfa-3";

export default function PdfToPdfaPage() {
  const [variant, setVariant] = useState<Variant>("pdfa-2");

  return (
    <SingleFileTool
      title="PDF to PDF/A"
      slug="pdf-to-pdfa"
      description="Convert to the ISO-standardized format for long-term archiving."
      endpoint="pdf-to-pdfa"
      onRun={runTool}
      controls={({ busy, run }) => (
        <>
          <Field label="Standard">
            <RadioRow
              name="variant"
              value={variant}
              onChange={setVariant}
              options={[
                {
                  value: "pdfa-1",
                  label: "PDF/A-1",
                  hint: "Strictest and oldest. Widest long-term support.",
                },
                {
                  value: "pdfa-2",
                  label: "PDF/A-2",
                  hint: "Allows JPEG 2000 and transparency. A good default.",
                },
                {
                  value: "pdfa-3",
                  label: "PDF/A-3",
                  hint: "Same as A-2, but may embed any attached file.",
                },
              ]}
            />
          </Field>

          <p className="mb-4 text-xs text-muted">
            Archiving embeds every font and fixes colour so the file looks the
            same years from now. It does not add searchable text — use OCR PDF
            for that.
          </p>

          <SubmitButton
            label="CONVERT TO PDF/A"
            busy={busy}
            onClick={() => run({ variant })}
          />
        </>
      )}
    />
  );
}
