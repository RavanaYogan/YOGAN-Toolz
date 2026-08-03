"use client";

/**
 * Renders PDF page thumbnails in the browser with pdf.js.
 *
 * Done client-side on purpose: the file is already in the browser, so previewing
 * it needs no upload round-trip and no server-side rendering.
 */

export type Thumbnail = {
  /** 1-based page number in the original document. */
  pageNumber: number;
  dataUrl: string;
};

const THUMB_WIDTH = 180;

export async function renderThumbnails(
  file: File,
  onProgress?: (done: number, total: number) => void,
): Promise<Thumbnail[]> {
  const pdfjs = await import("pdfjs-dist");
  // The worker ships with the package; point pdf.js at it as a real URL so the
  // bundler emits it rather than trying to inline a Node path.
  pdfjs.GlobalWorkerOptions.workerSrc = new URL(
    "pdfjs-dist/build/pdf.worker.min.mjs",
    import.meta.url,
  ).toString();

  const data = new Uint8Array(await file.arrayBuffer());
  // Keep the loading task: it owns destroy(), which tears down the worker.
  const loadingTask = pdfjs.getDocument({ data });
  const doc = await loadingTask.promise;

  try {
    const thumbnails: Thumbnail[] = [];
    for (let pageNumber = 1; pageNumber <= doc.numPages; pageNumber++) {
      const page = await doc.getPage(pageNumber);
      const base = page.getViewport({ scale: 1 });
      const viewport = page.getViewport({ scale: THUMB_WIDTH / base.width });

      const canvas = document.createElement("canvas");
      canvas.width = Math.ceil(viewport.width);
      canvas.height = Math.ceil(viewport.height);
      const context = canvas.getContext("2d");
      if (!context) throw new Error("Canvas is unavailable in this browser.");

      await page.render({ canvas, canvasContext: context, viewport }).promise;
      thumbnails.push({ pageNumber, dataUrl: canvas.toDataURL("image/jpeg", 0.7) });
      page.cleanup();
      onProgress?.(pageNumber, doc.numPages);
    }
    return thumbnails;
  } finally {
    await loadingTask.destroy();
  }
}
