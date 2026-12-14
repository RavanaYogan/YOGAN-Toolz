import { getAccessToken, supabase } from "@/lib/supabase";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type UploadKind =
  | "pdf"
  | "image"
  | "video"
  | "audio"
  | "text"
  | "zip"
  | "damaged_pdf"
  | "any";

/** Image pickers name HEIC and HEIF too: desktops often give those files no MIME type. */
export const IMAGE_ACCEPT = "image/*,.heic,.heif";
/**
 * Every video container ffmpeg reads. Extensions as well as video/*, since
 * browsers give some of these (.mkv, .ts, .mts, .vob) no video MIME type.
 */
export const VIDEO_ACCEPT =
  "video/*,.mp4,.m4v,.mov,.mkv,.webm,.avi,.wmv,.asf,.flv,.f4v,.3gp,.3g2,.ts,.mts,.m2ts,.mpg,.mpeg,.vob,.ogv,.mxf,.dv,.rm,.rmvb,.divx";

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
  /** Short-lived download permission on the hosted site, where links cannot carry a login header. */
  download_token?: string | null;
  /** Text read from the file as Markdown, for tools that extract it (OCR PDF). */
  text?: string | null;
};

export class ApiError extends Error {}

/**
 * fetch, but a dead backend reports itself instead of surfacing as a bare
 * TypeError that every caller turns into "something failed".
 *
 * The usual cause is simply that the API is not running, so say that.
 */
async function apiFetch(url: string, init: RequestInit): Promise<Response> {
  const token = await getAccessToken();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(url, { ...init, headers });
  } catch {
    throw new ApiError(
      `Cannot reach the PDF service at ${API_BASE}. Start the backend, then try again.`,
    );
  }
  if (response.status === 401) {
    // A rejected token (for example a sign-in whose time ran out) needs a fresh sign-in.
    if (token) await supabase?.auth.signOut();
    throw new ApiError(
      token
        ? await readError(response)
        : "Your session has ended. Sign in again to continue.",
    );
  }
  return response;
}

/** When the signed-in user's access ends, in epoch seconds, or null when it does not. */
export async function getSessionExpiry(): Promise<number | null> {
  const response = await apiFetch(`${API_BASE}/api/v1/session`, { method: "GET" });
  if (!response.ok) throw new ApiError(await readError(response));
  const body: { expires_at: number | null } = await response.json();
  return body.expires_at;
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

function isHeif(file: File): boolean {
  return /\.hei[cf]$/i.test(file.name) || /^image\/hei[cf]/.test(file.type);
}

/**
 * Object URL for showing an uploaded image. HEIC is shown from the server's
 * JPEG copy, since most browsers cannot draw HEIC themselves.
 */
export async function imagePreviewUrl(file: File, uploaded: UploadedFile): Promise<string> {
  if (!isHeif(file)) return URL.createObjectURL(file);
  const response = await apiFetch(`${API_BASE}/api/v1/files/${uploaded.file_id}/content`, {
    method: "GET",
  });
  if (!response.ok) throw new ApiError(await readError(response));
  return URL.createObjectURL(await response.blob());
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

/** JPEG stills of an uploaded video at `times` seconds, as data URLs; null where none could be read. */
export async function videoFrames(
  fileId: string,
  times: number[],
  width = 320,
): Promise<(string | null)[]> {
  const response = await apiFetch(`${API_BASE}/api/v1/tools/video-frames`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file_id: fileId, times, width }),
  });
  if (!response.ok) throw new ApiError(await readError(response));
  const body: { frames: (string | null)[] } = await response.json();
  return body.frames;
}

export type SocialVideoInfo = {
  title: string;
  uploader: string;
  duration: number;
  /** Inlined as a data URI, so the browser never contacts the platform itself. */
  thumbnail: string | null;
  /** Height of the best rendition on offer, or of the photo. 0 when unknown. */
  height: number;
  /** "image" for a Pinterest photo pin, saved as a JPG. */
  kind: "video" | "image";
  /** Width of the best rendition or of the photo. 0 when unknown. */
  width: number;
};

export type InstagramPostInfo = {
  title: string;
  uploader: string;
  thumbnail: string | null;
  items: { kind: "video" | "image"; width: number; height: number }[];
};

/** Reads a Pinterest or Instagram post's details; `slug` is the tool's slug. */
export async function socialVideoInfo<Info = SocialVideoInfo>(slug: string, url: string): Promise<Info> {
  const infoPath = slug.replace(/-download$/, "-info");
  const response = await apiFetch(`${API_BASE}/api/v1/tools/${infoPath}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  if (!response.ok) throw new ApiError(await readError(response));
  return response.json();
}

export function socialVideoDownload(slug: string, url: string): Promise<ProcessResult> {
  return runTool(slug, { url });
}

export function downloadUrl(resultId: string, downloadToken?: string | null): string {
  const url = `${API_BASE}/api/v1/results/${resultId}/download`;
  return downloadToken ? `${url}?token=${encodeURIComponent(downloadToken)}` : url;
}

/**
 * The same file, flagged as an inline render.
 *
 * The API audits every result that leaves it. Without this flag, showing a
 * preview would be recorded as a download the user never performed.
 */
export function previewUrl(resultId: string, downloadToken?: string | null): string {
  const url = downloadUrl(resultId, downloadToken);
  return `${url}${url.includes("?") ? "&" : "?"}preview=true`;
}

export type FormField = {
  name: string;
  kind: "text" | "checkbox" | "radio" | "choice";
  value: string | boolean;
  options: string[];
  multiline: boolean;
  max_length: number | null;
};

/** The fillable fields of an uploaded PDF, for PDF Form Filler. */
export async function formFields(fileId: string): Promise<FormField[]> {
  const response = await apiFetch(`${API_BASE}/api/v1/tools/form-fields`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file_id: fileId }),
  });
  if (!response.ok) throw new ApiError(await readError(response));
  const body: { fields: FormField[] } = await response.json();
  return body.fields;
}

export type ShareLink = {
  share_id: string;
  filename: string;
  /** Epoch second the link stops working. */
  expires_at: number;
  /** Full public URL of the link. */
  url: string;
};

/** Makes a 24-hour public link to an uploaded PDF. */
export async function createShare(fileId: string): Promise<ShareLink> {
  const response = await apiFetch(`${API_BASE}/api/v1/shares`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file_id: fileId }),
  });
  if (!response.ok) throw new ApiError(await readError(response));
  const body: Omit<ShareLink, "url"> & { path: string } = await response.json();
  return { ...body, url: `${API_BASE}${body.path}` };
}

/** Stops a share link working now. */
export async function revokeShare(shareId: string): Promise<void> {
  const response = await apiFetch(
    `${API_BASE}/api/v1/shares/${encodeURIComponent(shareId)}/revoke`,
    { method: "POST" },
  );
  if (!response.ok) throw new ApiError(await readError(response));
}
