import SocialDownload from "@/components/SocialDownload";

export default function InstagramPostDownloadPage() {
  return (
    <SocialDownload
      slug="instagram-post-download"
      title="Instagram Post download"
      description="Paste a public post link and save every photo and video in it."
      platform="Instagram"
      placeholder="https://www.instagram.com/p/..."
    />
  );
}
