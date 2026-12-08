import SocialDownload from "@/components/SocialDownload";

export default function PinterestDownloadPage() {
  return (
    <SocialDownload
      slug="pinterest-download"
      title="Pinterest download"
      description="Paste a pin link and save its video as an MP4."
      platform="Pinterest"
      placeholder="https://www.pinterest.com/pin/... or https://pin.it/..."
    />
  );
}
