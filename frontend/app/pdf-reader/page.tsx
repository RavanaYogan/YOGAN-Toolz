import PdfReader from "@/components/PdfReader";
import ToolShell from "@/components/ToolShell";

export default function PdfReaderPage() {
  return (
    <ToolShell
      title="PDF Reader"
      slug="pdf-reader"
      description="Open and read a PDF right in your browser. The file never leaves your device."
      requiresSignIn={false}
    >
      <PdfReader />
    </ToolShell>
  );
}
