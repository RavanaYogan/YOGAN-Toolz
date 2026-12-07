import HubHeader from "@/components/HubHeader";
import HubSeo from "@/components/HubSeo";
import ToolGrid from "@/components/ToolGrid";
import { pageMetadata } from "@/lib/seo";
import { toolsInDomain } from "@/lib/tools";

export const metadata = pageMetadata({
  title: "Free Image Tools Online: Resize, Compress, Remove Background",
  description:
    "Free online image tools: resize, compress, convert, crop, upscale, remove background and watermark, enhance and denoise photos.",
  path: "/images",
});

export default function ImageHub() {
  const tools = toolsInDomain("image");

  return (
    <main className="mx-auto w-full max-w-7xl px-6 pb-20 pt-14">
      <HubHeader domain="image" count={tools.length} />
      <ToolGrid domain="image" />
      <HubSeo domain="image" />
    </main>
  );
}
