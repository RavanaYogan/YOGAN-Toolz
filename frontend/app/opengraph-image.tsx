import { ImageResponse } from "next/og";

export const alt = "YOGAN-Toolz: free online PDF, image and video tools";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/** The link preview card for every page that has no image of its own. */
export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          padding: 80,
          background: "linear-gradient(135deg, #0b0d14 0%, #1a1030 60%, #3a0f24 100%)",
          color: "#ffffff",
        }}
      >
        <div style={{ fontSize: 34, color: "#ff8fab", letterSpacing: 4 }}>YOGAN-TOOLZ</div>
        <div style={{ marginTop: 24, fontSize: 76, fontWeight: 700, lineHeight: 1.05 }}>
          Free PDF tools online
        </div>
        <div style={{ marginTop: 28, fontSize: 36, color: "#c9c9d6" }}>
          Compress, merge, split, edit and convert PDFs. Plus image and video tools.
        </div>
        <div style={{ marginTop: 44, display: "flex", gap: 18, fontSize: 26 }}>
          {["41 tools", "No watermark", "Private", "Free forever"].map((label) => (
            <div
              key={label}
              style={{ padding: "10px 22px", borderRadius: 999, border: "2px solid rgba(255,255,255,0.25)" }}
            >
              {label}
            </div>
          ))}
        </div>
      </div>
    ),
    size,
  );
}
