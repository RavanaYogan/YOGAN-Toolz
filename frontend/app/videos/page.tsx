import HubHeader from "@/components/HubHeader";
import ToolGrid from "@/components/ToolGrid";
import { toolsInDomain } from "@/lib/tools";

export const metadata = {
  title: "Video tools · YOGAN-Toolz",
  description: "Turn footage into something you can drop into a document or a chat.",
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
