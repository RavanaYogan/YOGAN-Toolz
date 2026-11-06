const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type UploadKind = "pdf" | "image" | "video" | "damaged_pdf" | "any";

export type UploadedFile = {
  file_id: string;
  filename: string;
  page_count: number;
  encrypted: boolean;
  kind: string;
  /** Display facts about the upload, e.g. a video's duration and resolution. */
  details?: Record<string, string>;
};

export type ProcessResult = {
  status: string;
  result_id: string;
  filename: string;
  /** Set for single-PDF results. */
  page_count: number | null;
  /** Set for ZIP results. */
  file_count: number | null;
  details: Record<string, string | number>;
};

export class ApiError extends Error {}

/**
 * fetch, but a dead backend reports itself instead of surfacing as a bare
 * TypeError that every caller turns into "something failed".
 *
 * The usual cause is simply that the API is not running, so say that.
 */
async function apiFetch(url: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(url, init);
  } catch {
    throw new ApiError(
      `Cannot reach the PDF service at ${API_BASE}. Start the backend, then try again.`,
    );
  }
}

async function readError(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) return body.detail[0]?.msg ?? "Invalid request.";
  } catch {
    // Fall through to the generic message.
  }
  return "Something went wrong. Please try again.";
}

export async function uploadFile(
  file: File,
  kind: UploadKind = "pdf",
): Promise<UploadedFile> {
  const form = new FormData();
  form.append("file", file);

  const response = await apiFetch(`${API_BASE}/api/v1/files/upload?kind=${kind}`, {
    method: "POST",
    body: form,
  });
  if (!response.ok) throw new ApiError(await readError(response));
  return response.json();
}

/** Uploads in flight at once. Enough to keep the pipe full without flooding it. */
const UPLOAD_CONCURRENCY = 4;

/**
 * Uploads many files a few at a time and returns them in input order.
 * Stops starting new uploads once one fails, and rethrows that failure.
 */
export async function uploadMany(
  files: File[],
  kind: UploadKind,
  onProgress: (done: number) => void,
): Promise<UploadedFile[]> {
  const uploaded: UploadedFile[] = new Array(files.length);
  let next = 0;
  let done = 0;
  let failed = false;

  async function worker() {
    while (!failed && next < files.length) {
      const index = next++;
      try {
        uploaded[index] = await uploadFile(files[index], kind);
      } catch (uploadError) {
        failed = true;
        throw uploadError;
      }
      done += 1;
      onProgress(done);
    }
  }

  await Promise.all(
    Array.from({ length: Math.min(UPLOAD_CONCURRENCY, files.length) }, worker),
  );
  return uploaded;
}

/** POSTs to a tool endpoint and returns its result. */
export async function runTool(
  tool: string,
  payload: Record<string, unknown>,
): Promise<ProcessResult> {
  const response = await apiFetch(`${API_BASE}/api/v1/tools/${tool}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new ApiError(await readError(response));
  return response.json();
}

export function mergePdf(fileIds: string[]): Promise<ProcessResult> {
  return runTool("merge", { file_ids: fileIds });
}

/** Zips uploaded files, each stored at its given path inside the archive. */
export function zipFiles(
  entries: { file_id: string; path: string }[],
  outputFilename: string,
): Promise<ProcessResult> {
  return runTool("folder-to-zip", { entries, output_filename: outputFilename });
}

export function mergeVideos(fileIds: string[]): Promise<ProcessResult> {
  return runTool("merge-video", { file_ids: fileIds });
}

export type YouTubeQuality = {
  height: number;
  label: string;
  /** Estimated bytes for the merged video and audio. 0 when unknown. */
  estimated_bytes: number;
};

export type YouTubeInfo = {
  video_id: string;
  title: string;
  uploader: string;
  duration: number;
  /** Inlined as a data URI, so the browser never contacts Google itself. */
  thumbnail: string | null;
  qualities: YouTubeQuality[];
};

/** Reads a video's details and the qualities it actually offers. */
export async function youtubeInfo(url: string): Promise<YouTubeInfo> {
  const response = await apiFetch(`${API_BASE}/api/v1/tools/youtube-info`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  if (!response.ok) throw new ApiError(await readError(response));
  return response.json();
}

export function youtubeDownload(
  url: string,
  height: number,
): Promise<ProcessResult> {
  return runTool("youtube-download", { url, height });
}

export type UsageStat = {
  used_bytes: number;
  total_bytes: number;
  percent: number;
};

export type GpuStat = {
  name: string;
  /** Null until a second reading exists to measure the load against. */
  percent: number | null;
  /** Null for integrated GPUs, which share system RAM. */
  memory: UsageStat | null;
  temperature_c: number | null;
  clock_mhz: number | null;
};

export type SystemStats = {
  cpu_percent: number;
  cpu_cores: number;
  load_average: number[] | null;
  temperature_c: number | null;
  gpu: GpuStat | null;
  memory: UsageStat;
  swap: UsageStat;
  disk: UsageStat;
  uptime_seconds: number;
};

export async function systemStats(): Promise<SystemStats> {
  const response = await apiFetch(`${API_BASE}/api/v1/system/stats`, {
    cache: "no-store",
  });
  if (!response.ok) throw new ApiError(await readError(response));
  return response.json();
}

export function downloadUrl(resultId: string): string {
  return `${API_BASE}/api/v1/results/${resultId}/download`;
}

/**
 * The same file, flagged as an inline render.
 *
 * The API audits every result that leaves it. Without this flag, showing a
 * preview would be recorded as a download the user never performed.
 */
export function previewUrl(resultId: string): string {
  return `${downloadUrl(resultId)}?preview=true`;
}
