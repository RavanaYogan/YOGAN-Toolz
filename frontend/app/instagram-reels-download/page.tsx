import SocialDownload from "@/components/SocialDownload";

export default function InstagramReelsDownloadPage() {
  return (
    <SocialDownload
      slug="instagram-reels-download"
      title="Instagram Reels download"
      description="Paste a public Reel link and save it as an MP4 with its sound."
      platform="Instagram"
      placeholder="https://www.instagram.com/reel/..."
    />
  );
}
