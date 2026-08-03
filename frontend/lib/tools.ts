import {
  Clapperboard,
  Combine,
  Crop,
  FileCheck2,
  FileImage,
  FileStack,
  FileType2,
  Hash,
  Image as ImageIcon,
  Lock,
  LockOpen,
  Minimize2,
  RotateCw,
  Scissors,
  SquareStack,
  Stamp,
  Trash2,
  Wrench,
} from "lucide-react";
import type { CSSProperties } from "react";
import type { LucideIcon } from "lucide-react";

export const CATEGORIES = [
  "Organize PDF",
  "Optimize PDF",
  "Convert to PDF",
  "Convert from PDF",
  "Edit PDF",
  "PDF Security",
  "Media",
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
  Media: {
    tint: "rgb(139 92 246 / 0.22)",
    ink: "#dcc9ff",
    glow: "rgb(139 92 246 / 0.6)",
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
export const DOMAINS = ["pdf", "image", "video"] as const;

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
    blurb: "Move between pictures and pages, in either direction.",
  },
  video: {
    href: "/videos",
    label: "Videos",
    title: "Video tools",
    blurb: "Turn footage into something you can drop into a document or a chat.",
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

export const TOOLS: Tool[] = [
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
];

export const TOOLS_BY_CATEGORY = CATEGORIES.map((category) => ({
  category,
  tools: TOOLS.filter((tool) => tool.category === category),
}));

export function toolsInDomain(domain: Domain): Tool[] {
  return TOOLS.filter((tool) => tool.domain === domain);
}
