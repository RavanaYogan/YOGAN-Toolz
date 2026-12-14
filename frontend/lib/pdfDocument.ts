import type { PDFDocumentLoadingTask } from "pdfjs-dist";

/** Starts loading a PDF in the browser. The task owns destroy(), which tears down the worker. */
export async function openDocument(file: File): Promise<PDFDocumentLoadingTask> {
  const pdfjs = await import("pdfjs-dist");
  pdfjs.GlobalWorkerOptions.workerSrc = new URL(
    "pdfjs-dist/build/pdf.worker.min.mjs",
    import.meta.url,
  ).toString();
  const data = new Uint8Array(await file.arrayBuffer());
  return pdfjs.getDocument({ data });
}
