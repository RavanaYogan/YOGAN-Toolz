import {
  Clapperboard,
  Columns2,
  CloudDownload,
  Combine,
  Crop,
  Droplet,
  Eraser,
  FileCheck2,
  FileImage,
  FileStack,
  Files,
  FileType2,
  FlipHorizontal2,
  FolderArchive,
  Gauge,
  Hash,
  Image as ImageIcon,
  ImageMinus,
  ImageUp,
  Lock,
  LockOpen,
  Minimize2,
  Music,
  Rewind,
  RotateCw,
  Scaling,
  Scissors,
  SquareStack,
  Stamp,
  Trash2,
  WandSparkles,
  Wrench,
} from "lucide-react";
import type { CSSProperties } from "react";
import type { LucideIcon } from "lucide-react";

import { YOUTUBE_ENABLED } from "@/lib/site";

export const CATEGORIES = [
  "Organize PDF",
  "Optimize PDF",
  "Convert to PDF",
  "Convert from PDF",
  "Edit PDF",
  "PDF Security",
  "Image",
  "Media",
  "Files",
] as const;

export type Category = (typeof CATEGORIES)[number];

/**
 * Per-category glass tint. Each entry sets the tile's inner colour and the
 * glow it throws, so a card is identifiable by hue before its title is read.
 */
export const CATEGORY_TINTS: Record<Category, { tint: string; ink: string; glow: string }> = {
  "Organize PDF": {
    tint: "rgb(255 61 110 / 0.20)",
    ink: "#ffb3c6",
    glow: "rgb(255 61 110 / 0.55)",
  },
  "Optimize PDF": {
    tint: "rgb(16 231 168 / 0.18)",
    ink: "#9ff5d8",
    glow: "rgb(16 231 168 / 0.5)",
  },
  "Convert to PDF": {
    tint: "rgb(255 176 46 / 0.20)",
    ink: "#ffdca6",
    glow: "rgb(255 176 46 / 0.5)",
  },
  "Convert from PDF": {
    tint: "rgb(56 189 248 / 0.20)",
    ink: "#b6e6ff",
    glow: "rgb(56 189 248 / 0.5)",
  },
  "Edit PDF": {
    tint: "rgb(217 70 239 / 0.20)",
    ink: "#f2c2ff",
    glow: "rgb(217 70 239 / 0.5)",
  },
  "PDF Security": {
    tint: "rgb(99 102 241 / 0.22)",
    ink: "#c3c6ff",
    glow: "rgb(99 102 241 / 0.55)",
  },
  Image: {
    tint: "rgb(45 212 191 / 0.20)",
    ink: "#a5f3e4",
    glow: "rgb(45 212 191 / 0.55)",
  },
  Media: {
    tint: "rgb(139 92 246 / 0.22)",
    ink: "#dcc9ff",
    glow: "rgb(139 92 246 / 0.6)",
  },
  Files: {
    tint: "rgb(250 204 21 / 0.20)",
    ink: "#fde68a",
    glow: "rgb(250 204 21 / 0.5)",
  },
};

/** The same tints as inline style props, for the tile element. */
export function tileStyle(category: Category) {
  const { tint, ink, glow } = CATEGORY_TINTS[category];
  return {
    "--tile-tint": tint,
    "--tile-ink": ink,
    "--tile-glow": glow,
  } as CSSProperties;
}

/**
 * Which hub a tool lives under. The nav splits the catalog by what you bring to
 * it, not by what comes out: JPG to PDF starts from images, so it belongs with
 * the image tools even though it writes a PDF.
 */
export const DOMAINS = ["pdf", "image", "video", "files"] as const;

export type Domain = (typeof DOMAINS)[number];

export const DOMAIN_META: Record<
  Domain,
  { href: string; label: string; title: string; blurb: string }
> = {
  pdf: {
    href: "/pdf",
    label: "PDF",
    title: "PDF tools",
    blurb:
      "Merge, split, compress, rotate, watermark, unlock and repair documents.",
  },
  image: {
    href: "/images",
    label: "Images",
    title: "Image tools",
    blurb:
      "Resize, compress, retouch and convert pictures — and move between images and pages.",
  },
  video: {
    href: "/videos",
    label: "Videos",
    title: "Video tools",
    blurb: "Turn footage into something you can drop into a document or a chat.",
  },
  files: {
    href: "/files",
    label: "Files",
    title: "File tools",
    blurb: "Pack files or whole folders of anything into a single archive.",
  },
};

export type Tool = {
  slug: string;
  title: string;
  description: string;
  category: Category;
  domain: Domain;
  icon: LucideIcon;
  /** True only when the whole vertical ships: processor -> tests -> API -> page. */
  available: boolean;
  isNew?: boolean;
};

const ALL_TOOLS: Tool[] = [
  // --- Organize PDF ---
  {
    slug: "merge-pdf",
    title: "Merge PDF",
    description:
      "Combine PDFs in the order you want with the easiest PDF merger available.",
    category: "Organize PDF",
    domain: "pdf",
    icon: Combine,
    available: true,
  },
  {
    slug: "split-pdf",
    title: "Split PDF",
    description:
      "Separate one page or a whole set for easy conversion into independent PDF files.",
    category: "Organize PDF",
    domain: "pdf",
    icon: Scissors,
    available: true,
  },
  {
    slug: "remove-pages",
    title: "Remove pages",
    description: "Delete the pages you don't need and keep the rest in one PDF.",
    category: "Organize PDF",
    domain: "pdf",
    icon: Trash2,
    available: true,
  },
  {
    slug: "extract-pages",
    title: "Extract pages",
    description: "Pull selected pages out of a PDF into a brand new document.",
    category: "Organize PDF",
    domain: "pdf",
    icon: FileStack,
    available: true,
  },
  {
    slug: "organize-pdf",
    title: "Organize PDF",
    description:
      "Sort pages of your PDF however you like. Delete pages or add pages to your document.",
    category: "Organize PDF",
    domain: "pdf",
    icon: SquareStack,
    available: true,
  },

  // --- Optimize PDF ---
  {
    slug: "compress-pdf",
    title: "Compress PDF",
    description: "Reduce file size while optimizing for maximal PDF quality.",
    category: "Optimize PDF",
    domain: "pdf",
    icon: Minimize2,
    available: true,
  },
  {
    slug: "repair-pdf",
    title: "Repair PDF",
    description: "Repair a damaged PDF and recover data from a corrupt PDF.",
    category: "Optimize PDF",
    domain: "pdf",
    icon: Wrench,
    available: true,
  },
  {
    slug: "ocr-pdf",
    title: "OCR PDF",
    description: "Convert scanned PDFs into searchable and selectable documents.",
    category: "Optimize PDF",
    domain: "pdf",
    icon: FileType2,
    available: true,
  },


  // --- Image ---
  {
    slug: "resize-image",
    title: "Resize image",
    description: "Scale a picture to an exact size, or fit it inside a box.",
    category: "Image",
    domain: "image",
    icon: Scaling,
    available: true,
    isNew: true,
  },
  {
    slug: "compress-image",
    title: "Compress image",
    description: "Cut a picture's file size down with a quality you choose.",
    category: "Image",
    domain: "image",
    icon: Minimize2,
    available: true,
    isNew: true,
  },
  {
    slug: "convert-image",
    title: "Convert image",
    description: "Move between JPG, PNG, WEBP, TIFF and BMP.",
    category: "Image",
    domain: "image",
    icon: FileType2,
    available: true,
    isNew: true,
  },
  {
    slug: "crop-image",
    title: "Crop image",
    description: "Trim a picture down to the part that matters.",
    category: "Image",
    domain: "image",
    icon: Crop,
    available: true,
    isNew: true,
  },
  {
    slug: "rotate-flip-image",
    title: "Rotate & flip",
    description: "Turn a picture in quarter steps, or mirror it.",
    category: "Image",
    domain: "image",
    icon: FlipHorizontal2,
    available: true,
    isNew: true,
  },
  {
    slug: "upscale-image",
    title: "Upscale image",
    description: "Enlarge a picture 2x to 4x with Lanczos and edge sharpening.",
    category: "Image",
    domain: "image",
    icon: ImageUp,
    available: true,
    isNew: true,
  },
  {
    slug: "remove-background",
    title: "Remove background",
    description: "Cut the subject out onto transparency, automatically or by colour.",
    category: "Image",
    domain: "image",
    icon: ImageMinus,
    available: true,
    isNew: true,
  },
  {
    slug: "remove-watermark",
    title: "Remove watermark",
    description: "Mark a logo or caption and rebuild the pixels underneath.",
    category: "Image",
    domain: "image",
    icon: Eraser,
    available: true,
    isNew: true,
  },
  {
    slug: "auto-enhance",
    title: "Auto enhance",
    description: "Even out contrast and lift colour on a flat photo.",
    category: "Image",
    domain: "image",
    icon: WandSparkles,
    available: true,
    isNew: true,
  },
  {
    slug: "compare-images",
    title: "Compare images",
    description: "Put two images side by side, with your own small label on each.",
    category: "Image",
    domain: "image",
    icon: Columns2,
    available: true,
    isNew: true,
  },
  {
    slug: "denoise-image",
    title: "Denoise image",
    description: "Clear sensor grain from a photo while keeping its edges.",
    category: "Image",
    domain: "image",
    icon: Droplet,
    available: true,
    isNew: true,
  },

  // --- Convert to PDF ---
  {
    slug: "jpg-to-pdf",
    title: "JPG to PDF",
    description:
      "Convert JPG images to PDF in seconds. Easily adjust orientation and margins.",
    category: "Convert to PDF",
    domain: "image",
    icon: ImageIcon,
    available: true,
  },

  // --- Convert from PDF ---
  {
    slug: "pdf-to-jpg",
    title: "PDF to JPG",
    description: "Convert each PDF page into a JPG, or extract all images in a PDF.",
    category: "Convert from PDF",
    domain: "image",
    icon: FileImage,
    available: true,
  },
  {
    slug: "pdf-to-pdfa",
    title: "PDF to PDF/A",
    description:
      "Transform your PDF to PDF/A, the ISO-standardized version for long-term archiving.",
    category: "Convert from PDF",
    domain: "pdf",
    icon: FileCheck2,
    available: true,
  },

  // --- Edit PDF ---
  {
    slug: "rotate-pdf",
    title: "Rotate PDF",
    description: "Rotate your PDFs the way you need them, one page or all at once.",
    category: "Edit PDF",
    domain: "pdf",
    icon: RotateCw,
    available: true,
  },
  {
    slug: "page-numbers",
    title: "Add page numbers",
    description:
      "Add page numbers into PDFs with ease. Choose your position and starting number.",
    category: "Edit PDF",
    domain: "pdf",
    icon: Hash,
    available: true,
  },
  {
    slug: "watermark-pdf",
    title: "Add watermark",
    description:
      "Stamp text over your PDF. Choose the opacity, angle and size.",
    category: "Edit PDF",
    domain: "pdf",
    icon: Stamp,
    available: true,
  },
  {
    slug: "crop-pdf",
    title: "Crop PDF",
    description:
      "Crop the margins of a PDF, on one page or the whole document.",
    category: "Edit PDF",
    domain: "pdf",
    icon: Crop,
    available: true,
  },

  // --- PDF Security ---
  {
    slug: "unlock-pdf",
    title: "Unlock PDF",
    description:
      "Remove PDF password security, giving you the freedom to use your PDFs as you want.",
    category: "PDF Security",
    domain: "pdf",
    icon: LockOpen,
    available: true,
  },
  {
    slug: "protect-pdf",
    title: "Protect PDF",
    description:
      "Protect PDF files with a password. Encrypt PDF documents to prevent unauthorized access.",
    category: "PDF Security",
    domain: "pdf",
    icon: Lock,
    available: true,
  },

  // --- Media ---
  {
    slug: "youtube-download",
    title: "YouTube download",
    description:
      "Paste a link, pick 8K down to 360p, and get exactly that quality — video and audio joined.",
    category: "Media",
    domain: "video",
    icon: CloudDownload,
    available: true,
    isNew: true,
  },
  {
    slug: "video-to-gif",
    title: "Video to GIF",
    description:
      "Turn any clip into a looping GIF. Trim it, set the frame rate, and boomerang it.",
    category: "Media",
    domain: "video",
    icon: Clapperboard,
    available: true,
    isNew: true,
  },
  {
    slug: "trim-video",
    title: "Trim video",
    description: "Cut a clip down to the part you want, frame-accurate.",
    category: "Media",
    domain: "video",
    icon: Scissors,
    available: true,
    isNew: true,
  },
  {
    slug: "compress-video",
    title: "Compress video",
    description: "Shrink a video's file size without wrecking the picture.",
    category: "Media",
    domain: "video",
    icon: Minimize2,
    available: true,
    isNew: true,
  },
  {
    slug: "convert-video",
    title: "Convert video",
    description: "Switch between MP4, WEBM, MOV, MKV and AVI.",
    category: "Media",
    domain: "video",
    icon: FileType2,
    available: true,
    isNew: true,
  },
  {
    slug: "extract-audio",
    title: "Extract audio",
    description: "Pull the soundtrack out of a video as MP3, WAV, AAC or M4A.",
    category: "Media",
    domain: "video",
    icon: Music,
    available: true,
    isNew: true,
  },
  {
    slug: "merge-video",
    title: "Merge video",
    description: "Splice multiple clips into one, in the order you choose.",
    category: "Media",
    domain: "video",
    icon: Combine,
    available: true,
    isNew: true,
  },
  {
    slug: "rotate-video",
    title: "Rotate video",
    description: "Turn a sideways or upside-down clip the right way up.",
    category: "Media",
    domain: "video",
    icon: RotateCw,
    available: true,
    isNew: true,
  },
  {
    slug: "crop-video",
    title: "Crop video",
    description: "Cut the frame down to the region that matters.",
    category: "Media",
    domain: "video",
    icon: Crop,
    available: true,
    isNew: true,
  },
  {
    slug: "reverse-video",
    title: "Reverse video",
    description: "Play a short clip backwards, sound included.",
    category: "Media",
    domain: "video",
    icon: Rewind,
    available: true,
    isNew: true,
  },
  {
    slug: "speed-video",
    title: "Speed control",
    description: "Speed a clip up or slow it down, from 0.25x to 4x.",
    category: "Media",
    domain: "video",
    icon: Gauge,
    available: true,
    isNew: true,
  },

  // --- Files ---
  {
    slug: "folder-to-zip",
    title: "Folder to ZIP",
    description: "Zip a whole folder, subfolders included, with no size limit.",
    category: "Files",
    domain: "files",
    icon: FolderArchive,
    available: true,
    isNew: true,
  },
  {
    slug: "files-to-zip",
    title: "Files to ZIP",
    description: "Pick any files, of any type, and pack them into one ZIP.",
    category: "Files",
    domain: "files",
    icon: Files,
    available: true,
    isNew: true,
  },
];

/** Every tool this deployment offers. */
export const TOOLS: Tool[] = ALL_TOOLS.filter(
  (tool) => YOUTUBE_ENABLED || tool.slug !== "youtube-download",
);

export const TOOLS_BY_CATEGORY = CATEGORIES.map((category) => ({
  category,
  tools: TOOLS.filter((tool) => tool.category === category),
}));

export function toolsInDomain(domain: Domain): Tool[] {
  return TOOLS.filter((tool) => tool.domain === domain);
}
