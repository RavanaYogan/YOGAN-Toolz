import HubHeader from "@/components/HubHeader";
import ToolGrid from "@/components/ToolGrid";
import { toolsInDomain } from "@/lib/tools";

export const metadata = {
  title: "File tools · YOGAN-Toolz",
  description: "Pack files or whole folders of anything into a single archive.",
};

export default function FilesHub() {
  const tools = toolsInDomain("files");

  return (
    <main className="mx-auto w-full max-w-7xl px-6 pb-20 pt-14">
      <HubHeader domain="files" count={tools.length} />
      <ToolGrid domain="files" />
    </main>
  );
}
