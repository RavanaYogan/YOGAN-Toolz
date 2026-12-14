"use client";

import { useEffect, useRef, useState } from "react";
import type { PointerEvent, ReactNode } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import type { PDFDocumentLoadingTask, PDFDocumentProxy } from "pdfjs-dist";

import { openDocument } from "@/lib/pdfDocument";

export type PointerHandlers = {
  onPointerDown?: (event: PointerEvent<HTMLDivElement>) => void;
  onPointerMove?: (event: PointerEvent<HTMLDivElement>) => void;
  onPointerUp?: (event: PointerEvent<HTMLDivElement>) => void;
};

/** Where a pointer is on the page, as fractions of its width and height from the top left. */
export function pageFraction(event: PointerEvent<HTMLElement>, surface: HTMLElement) {
  const box = surface.getBoundingClientRect();
  return {
    x: Math.min(1, Math.max(0, (event.clientX - box.left) / box.width)),
    y: Math.min(1, Math.max(0, (event.clientY - box.top) / box.height)),
  };
}

/**
 * One page of the user's PDF, drawn in the browser from the file they picked,
 * with page buttons and an overlay for marks placed in page fractions.
 */
export default function PdfPageStage({
  file,
  pageNumber,
  onPageChange,
  onPageCount,
  overlay,
  handlers,
  cursor = "crosshair",
}: {
  file: File;
  pageNumber: number;
  onPageChange: (pageNumber: number) => void;
  onPageCount?: (pageCount: number) => void;
  overlay?: ReactNode;
  handlers?: PointerHandlers;
  cursor?: string;
}) {
  const [doc, setDoc] = useState<PDFDocumentProxy | null>(null);
  const [aspect, setAspect] = useState(1.414);
  const [width, setWidth] = useState(0);
  const [failed, setFailed] = useState(false);
  const holderRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const pageCountRef = useRef(onPageCount);

  useEffect(() => {
    pageCountRef.current = onPageCount;
  }, [onPageCount]);

  useEffect(() => {
    let task: PDFDocumentLoadingTask | null = null;
    let cancelled = false;
    (async () => {
      try {
        task = await openDocument(file);
        const opened = await task.promise;
        if (cancelled) return;
        setDoc(opened);
        pageCountRef.current?.(opened.numPages);
      } catch {
        if (!cancelled) setFailed(true);
      }
    })();
    return () => {
      cancelled = true;
      setDoc(null);
      void task?.destroy();
    };
  }, [file]);

  useEffect(() => {
    const holder = holderRef.current;
    if (!holder) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(holder);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!doc || !canvas || !width) return;
    let cancelled = false;
    let renderTask: { cancel: () => void; promise: Promise<void> } | null = null;
    (async () => {
      const page = await doc.getPage(pageNumber);
      if (cancelled) return;
      const natural = page.getViewport({ scale: 1 });
      setAspect(natural.height / natural.width);
      const pixelRatio = window.devicePixelRatio || 1;
      const viewport = page.getViewport({ scale: (width / natural.width) * pixelRatio });
      canvas.width = Math.ceil(viewport.width);
      canvas.height = Math.ceil(viewport.height);
      const context = canvas.getContext("2d");
      if (!context) return;
      renderTask = page.render({ canvas, canvasContext: context, viewport });
      try {
        await renderTask.promise;
      } catch {
        // Cancelled by a page change or resize: the next render replaces it.
      }
    })();
    return () => {
      cancelled = true;
      renderTask?.cancel();
    };
  }, [doc, pageNumber, width]);

  const pageCount = doc?.numPages ?? 0;

  return (
    <div className="mb-6">
      <div ref={holderRef} className="relative w-full bg-white shadow-[0_2px_12px_-4px_rgb(0_0_0/0.35)]">
        <div style={{ paddingTop: `${aspect * 100}%` }} />
        <canvas
          ref={canvasRef}
          aria-label={`Page ${pageNumber}`}
          className="absolute inset-0 h-full w-full"
        />
        <div
          className="absolute inset-0 touch-none select-none"
          style={{ cursor }}
          {...handlers}
        >
          {overlay}
        </div>
        {failed && (
          <p className="absolute inset-0 flex items-center justify-center p-6 text-center text-sm text-red-700">
            This PDF cannot be shown in the browser. The tool may still work on it.
          </p>
        )}
      </div>
      {pageCount > 1 && (
        <div className="mt-3 flex items-center justify-center gap-3 text-sm">
          <button
            type="button"
            className="btn-ghost flex h-9 w-9 items-center justify-center disabled:opacity-40"
            onClick={() => onPageChange(pageNumber - 1)}
            disabled={pageNumber <= 1}
            aria-label="Previous page"
          >
            <ChevronLeft size={16} aria-hidden />
          </button>
          <span className="tabular-nums text-muted">
            Page {pageNumber} of {pageCount}
          </span>
          <button
            type="button"
            className="btn-ghost flex h-9 w-9 items-center justify-center disabled:opacity-40"
            onClick={() => onPageChange(pageNumber + 1)}
            disabled={pageNumber >= pageCount}
            aria-label="Next page"
          >
            <ChevronRight size={16} aria-hidden />
          </button>
        </div>
      )}
    </div>
  );
}
