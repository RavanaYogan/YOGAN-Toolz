import HubHeader from "@/components/HubHeader";
import ToolGrid from "@/components/ToolGrid";
import { toolsInDomain } from "@/lib/tools";

export const metadata = {
  title: "Free Video Tools Online: Compress, Trim, Convert, Video to GIF",
  description:
    "Free online video tools: compress, trim, convert, merge, rotate, crop, reverse and speed up videos, extract audio and make GIFs.",
  alternates: { canonical: "/videos" },
};

export default function VideoHub() {
  const tools = toolsInDomain("video");

  return (
    <main className="mx-auto w-full max-w-7xl px-6 pb-20 pt-14">
      <HubHeader domain="video" count={tools.length} />
      <ToolGrid domain="video" />
    </main>
  );
}
