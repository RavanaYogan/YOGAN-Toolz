import HubHeader from "@/components/HubHeader";
import HubSeo from "@/components/HubSeo";
import ToolGrid from "@/components/ToolGrid";
import { pageMetadata } from "@/lib/seo";
import { toolsInDomain } from "@/lib/tools";

export const metadata = pageMetadata({
  title: "Free File Tools Online: Create ZIP Files",
  description:
    "Free online file tools: zip whole folders or a set of files into one archive.",
  path: "/files",
});

export default function FilesHub() {
  const tools = toolsInDomain("files");

  return (
    <main className="mx-auto w-full max-w-7xl px-6 pb-20 pt-14">
      <HubHeader domain="files" count={tools.length} />
      <ToolGrid domain="files" />
      <HubSeo domain="files" />
    </main>
  );
}
