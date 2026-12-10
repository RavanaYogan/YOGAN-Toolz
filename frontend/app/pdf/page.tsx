import HubHeader from "@/components/HubHeader";
import HubSeo from "@/components/HubSeo";
import ToolGrid from "@/components/ToolGrid";
import { pageMetadata } from "@/lib/seo";
import { toolsInDomain } from "@/lib/tools";

export const metadata = pageMetadata({
  title: "Free PDF Tools Online: Compress, Merge, Split, Edit PDF",
  description:
    "Free online PDF tools: compress, merge, split, rotate, watermark, protect, unlock, repair and OCR PDF files. No watermark, no ads.",
  path: "/pdf",
});

export default function PdfHub() {
  const tools = toolsInDomain("pdf");

  return (
    <main className="mx-auto w-full max-w-7xl px-6 pb-20 pt-14">
      <HubHeader domain="pdf" count={tools.length} />
      <ToolGrid domain="pdf" />
      <HubSeo domain="pdf" />
    </main>
  );
}
