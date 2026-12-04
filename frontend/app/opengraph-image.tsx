import { ImageResponse } from "next/og";

export const alt = "Dokumentz: free online PDF, image and video tools";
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
          background: "linear-gradient(135deg, #ffffff 0%, #f5f3ff 55%, #e0f2fe 100%)",
          color: "#1e1b4b",
        }}
      >
        <div style={{ fontSize: 34, color: "#7c3aed", letterSpacing: 4, fontWeight: 700 }}>DOKUMENTZ</div>
        <div style={{ marginTop: 24, fontSize: 76, fontWeight: 700, lineHeight: 1.05 }}>
          Free PDF tools online
        </div>
        <div style={{ marginTop: 28, fontSize: 36, color: "#4c4874" }}>
          Compress, merge, split, edit and convert PDFs. Plus image and video tools.
        </div>
        <div style={{ marginTop: 44, display: "flex", gap: 18, fontSize: 26 }}>
          {["41 tools", "No watermark", "Private", "Free forever"].map((label) => (
            <div
              key={label}
              style={{
                padding: "10px 22px",
                borderRadius: 999,
                border: "2px solid #7c3aed",
                color: "#6d28d9",
                background: "#ffffff",
                boxShadow: "4px 5px 0 #7dd3fc",
              }}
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
