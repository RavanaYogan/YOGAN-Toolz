import HubHeader from "@/components/HubHeader";
import ToolGrid from "@/components/ToolGrid";
import { toolsInDomain } from "@/lib/tools";

export const metadata = {
  title: "Free PDF Tools Online: Compress, Merge, Split, Edit PDF",
  description:
    "Free online PDF tools: compress, merge, split, rotate, watermark, OCR, protect, unlock and repair PDF files. No watermark, no ads.",
  alternates: { canonical: "/pdf" },
};

export default function PdfHub() {
  const tools = toolsInDomain("pdf");

  return (
    <main className="mx-auto w-full max-w-7xl px-6 pb-20 pt-14">
      <HubHeader domain="pdf" count={tools.length} />
      <ToolGrid domain="pdf" />
    </main>
  );
}
