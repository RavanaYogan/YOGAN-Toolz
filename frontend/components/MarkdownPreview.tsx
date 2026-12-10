"use client";

import { useState } from "react";
import { Check, Copy, FileDown } from "lucide-react";

type Props = {
  /** Markdown as the API returns it: "## Page N" headings, then the page's lines. */
  markdown: string;
  /** Name for the .md download, e.g. "scan_ocr.md". */
  filename: string;
};

type Block =
  | { kind: "heading"; text: string }
  | { kind: "paragraph"; lines: string[] }
  | { kind: "note"; text: string };

/** Drops the backslash the API puts before a line that would otherwise read as Markdown syntax. */
function unescapeLine(line: string): string {
  return line.startsWith("\\") ? line.slice(1) : line;
}

/** Splits the API's Markdown into headings and paragraphs; it never holds richer syntax. */
function toBlocks(markdown: string): Block[] {
  return markdown
    .split(/\n{2,}/)
    .map((chunk) => chunk.trim())
    .filter(Boolean)
    .map((chunk): Block => {
      if (chunk.startsWith("## "))
        return { kind: "heading", text: chunk.slice(3) };
      if (/^_.*_$/.test(chunk))
        return { kind: "note", text: chunk.slice(1, -1) };
      return { kind: "paragraph", lines: chunk.split("\n").map(unescapeLine) };
    });
}

export default function MarkdownPreview({ markdown, filename }: Props) {
  const [view, setView] = useState<"preview" | "markdown">("preview");
  const [copied, setCopied] = useState(false);
  const blocks = toBlocks(markdown);

  async function copyMarkdown() {
    try {
      await navigator.clipboard.writeText(markdown);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  }

  function downloadMarkdown() {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob([markdown], { type: "text/markdown" }),
    );
    link.download = filename;
    link.click();
    URL.revokeObjectURL(link.href);
  }

  const tabClass = (active: boolean) =>
    `rounded-lg px-3 py-1.5 text-sm transition-colors ${
      active
        ? "bg-ink/[0.08] font-medium text-foreground"
        : "text-muted hover:text-foreground"
    }`;

  return (
    <section className="mt-7 text-left" aria-label="Extracted text">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <div role="tablist" className="flex gap-1">
          <button
            type="button"
            role="tab"
            aria-selected={view === "preview"}
            className={tabClass(view === "preview")}
            onClick={() => setView("preview")}
          >
            Preview
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={view === "markdown"}
            className={tabClass(view === "markdown")}
            onClick={() => setView("markdown")}
          >
            Markdown
          </button>
        </div>
        <div className="ml-auto flex gap-2">
          <button
            type="button"
            onClick={copyMarkdown}
            className="btn-ghost inline-flex items-center gap-1.5 px-3 py-1.5 text-sm"
            aria-live="polite"
          >
            {copied ? (
              <Check size={14} aria-hidden />
            ) : (
              <Copy size={14} aria-hidden />
            )}
            {copied ? "Copied" : "Copy text"}
          </button>
          <button
            type="button"
            onClick={downloadMarkdown}
            className="btn-ghost inline-flex items-center gap-1.5 px-3 py-1.5 text-sm"
          >
            <FileDown size={14} aria-hidden />
            .md
          </button>
        </div>
      </div>
      <div className="max-h-96 overflow-auto rounded-2xl bg-ink/[0.04] p-5 shadow-[inset_0_0_0_1px_rgb(var(--ink-rgb)/0.11)]">
        {view === "markdown" ? (
          <pre className="whitespace-pre-wrap break-words font-mono text-xs leading-relaxed">
            {markdown}
          </pre>
        ) : (
          <div className="space-y-3 text-sm leading-relaxed">
            {blocks.map((block, index) =>
              block.kind === "heading" ? (
                <h3
                  key={index}
                  className="pt-2 text-xs font-semibold uppercase tracking-wide text-muted first:pt-0"
                >
                  {block.text}
                </h3>
              ) : block.kind === "note" ? (
                <p key={index} className="italic text-faint">
                  {block.text}
                </p>
              ) : (
                <p key={index} className="break-words">
                  {block.lines.map((line, lineIndex) => (
                    <span key={lineIndex}>
                      {lineIndex > 0 && <br />}
                      {line}
                    </span>
                  ))}
                </p>
              ),
            )}
          </div>
        )}
      </div>
    </section>
  );
}
