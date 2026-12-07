import { useId } from "react";

/** The Dokumentz mark: a page shaped like a D, a sky page behind it and a spark. */
export default function BrandMark({ className }: { className?: string }) {
  const id = useId();
  const tileId = `${id}-tile`;
  const pageId = `${id}-page`;
  const page = "M128,180 L200,108 H254 A148,148 0 0 1 254,404 H152 A24,24 0 0 1 128,380 Z";

  return (
    <svg viewBox="0 0 512 512" className={className} aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id={tileId} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#8b5cf6" />
          <stop offset="0.55" stopColor="#6d28d9" />
          <stop offset="1" stopColor="#312e81" />
        </linearGradient>
        <linearGradient id={pageId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffffff" />
          <stop offset="1" stopColor="#efe9ff" />
        </linearGradient>
      </defs>
      <rect width="512" height="512" rx="120" fill={`url(#${tileId})`} />
      <path d={page} fill="#38bdf8" transform="translate(30 26)" />
      <path d={page} fill={`url(#${pageId})`} />
      <path d="M128,180 L200,108 V164 A16,16 0 0 1 184,180 Z" fill="#c4b5fd" />
      <g stroke="#7c3aed" strokeWidth="22" strokeLinecap="round">
        <path d="M176,238 H318" />
        <path d="M176,286 H346" strokeOpacity="0.72" />
        <path d="M176,334 H276" strokeOpacity="0.45" />
      </g>
      <path
        d="M404,64 C408,96 416,104 448,108 C416,112 408,120 404,152 C400,120 392,112 360,108 C392,104 400,96 404,64 Z"
        fill="#fcd34d"
      />
    </svg>
  );
}
