import HubHeader from "@/components/HubHeader";
import ToolGrid from "@/components/ToolGrid";
import { toolsInDomain } from "@/lib/tools";

export const metadata = {
  title: "Free File Tools Online: Create ZIP Files",
  description:
    "Free online file tools: zip whole folders or a set of files into one archive.",
  alternates: { canonical: "/files" },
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
