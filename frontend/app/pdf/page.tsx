import HubHeader from "@/components/HubHeader";
import ToolGrid from "@/components/ToolGrid";
import { toolsInDomain } from "@/lib/tools";

export const metadata = {
  title: "PDF tools · YOGAN-Toolz",
  description: "Merge, split, compress, rotate, watermark, unlock and repair PDFs.",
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
