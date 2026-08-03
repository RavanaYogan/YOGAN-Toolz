import HubHeader from "@/components/HubHeader";
import ToolGrid from "@/components/ToolGrid";
import { toolsInDomain } from "@/lib/tools";

export const metadata = {
  title: "Image tools · YOGAN-Toolz",
  description: "Move between pictures and pages, in either direction.",
};

export default function ImageHub() {
  const tools = toolsInDomain("image");

  return (
    <main className="mx-auto w-full max-w-7xl px-6 pb-20 pt-14">
      <HubHeader domain="image" count={tools.length} />
      <ToolGrid domain="image" />
    </main>
  );
}
