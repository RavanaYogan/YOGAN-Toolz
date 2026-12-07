"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import ZoomableImage from "@/components/ZoomableImage";

type Props = {
  beforeSrc: string;
  afterSrc: string;
  afterAlt: string;
  /** Draw a checkerboard behind both images, for results that carry alpha. */
  checkerboard?: boolean;
};

type Mode = "before" | "after" | "compare";

type Dimensions = { width: number; height: number } | null;

function sameGeometry(a: Dimensions, b: Dimensions): boolean {
  return a !== null && b !== null && a.width === b.width && a.height === b.height;
}

/**
 * Before-and-after view of one image tool's work.
 *
 * The comparison offered depends on what the tool did. A wipe only makes sense
 * when both pictures occupy the same grid — for Denoise or Auto enhance it is
 * the clearest way to see a subtle change. Crop, Resize and Rotate change the
 * geometry, so those fall back to two panes side by side, where a wipe would
 * be comparing unrelated coordinates.
 */
export default function BeforeAfter({
  beforeSrc,
  afterSrc,
  afterAlt,
  checkerboard = false,
}: Props) {
  const [mode, setMode] = useState<Mode>("compare");
  const [beforeSize, setBeforeSize] = useState<Dimensions>(null);
  const [afterSize, setAfterSize] = useState<Dimensions>(null);
  const [beforeBroken, setBeforeBroken] = useState(false);
  const [split, setSplit] = useState(50);

  const wipeRef = useRef<HTMLDivElement>(null);
  const draggingRef = useRef(false);

  const measure = useCallback(
    (src: string, apply: (size: Dimensions) => void, fail?: () => void) => {
      const probe = new window.Image();
      probe.onload = () =>
        apply({ width: probe.naturalWidth, height: probe.naturalHeight });
      probe.onerror = () => fail?.();
      probe.src = src;
    },
    [],
  );

  useEffect(() => {
    measure(beforeSrc, setBeforeSize, () => setBeforeBroken(true));
  }, [beforeSrc, measure]);

  useEffect(() => {
    measure(afterSrc, setAfterSize);
  }, [afterSrc, measure]);

  const canWipe = sameGeometry(beforeSize, afterSize);

  const moveSplit = useCallback((clientX: number) => {
    const box = wipeRef.current?.getBoundingClientRect();
    if (!box || box.width === 0) return;
    setSplit(Math.min(Math.max(((clientX - box.left) / box.width) * 100, 0), 100));
  }, []);

  // The original could not be decoded by the browser — a TIFF, most likely.
  // Showing only the result beats showing a broken frame beside it.
  if (beforeBroken) {
    return (
      <ZoomableImage
        key={afterSrc}
        src={afterSrc}
        alt={afterAlt}
        checkerboard={checkerboard}
        heightClass="h-80"
      />
    );
  }

  const tabs: { value: Mode; label: string }[] = [
    { value: "before", label: "Before" },
    { value: "after", label: "After" },
    { value: "compare", label: "Compare" },
  ];

  return (
    <div>
      <div className="glass segmented mx-auto mb-3 w-fit">
        {tabs.map((tab) => (
          <button
            key={tab.value}
            type="button"
            aria-pressed={mode === tab.value}
            onClick={() => setMode(tab.value)}
            className={`relative z-10 rounded-full px-4 py-1.5 text-xs font-medium transition-colors duration-300 ${
              mode === tab.value
                ? "bg-accent/[0.1] text-foreground"
                : "text-muted hover:text-foreground"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {mode === "before" && (
        <ZoomableImage
          key={beforeSrc}
          src={beforeSrc}
          alt="The original image"
          checkerboard={checkerboard}
          onError={() => setBeforeBroken(true)}
        />
      )}

      {mode === "after" && (
        <ZoomableImage
          key={afterSrc}
          src={afterSrc}
          alt={afterAlt}
          checkerboard={checkerboard}
        />
      )}

      {mode === "compare" && canWipe && (
        <>
          <div
            ref={wipeRef}
            onPointerDown={(event) => {
              draggingRef.current = true;
              event.currentTarget.setPointerCapture(event.pointerId);
              moveSplit(event.clientX);
            }}
            onPointerMove={(event) => {
              if (draggingRef.current) moveSplit(event.clientX);
            }}
            onPointerUp={(event) => {
              draggingRef.current = false;
              event.currentTarget.releasePointerCapture(event.pointerId);
            }}
            className="relative h-80 w-full cursor-ew-resize touch-none overflow-hidden rounded-2xl shadow-[inset_0_0_0_1px_rgb(var(--ink-rgb)/0.15)]"
            style={
              checkerboard
                ? {
                    backgroundImage:
                      "repeating-conic-gradient(rgb(var(--ink-rgb) / 0.06) 0% 25%, transparent 0% 50%)",
                    backgroundSize: "18px 18px",
                  }
                : { background: "rgb(0 0 0 / 0.28)" }
            }
          >
            <div className="absolute inset-0 flex items-center justify-center">
              {/* eslint-disable-next-line @next/next/no-img-element -- a local
                  API stream, not a build-time asset next/image can optimise. */}
              <img
                src={afterSrc}
                alt={afterAlt}
                draggable={false}
                className="max-h-full max-w-full select-none object-contain"
              />
            </div>

            {/* The original, revealed left of the handle. Both panes lay the
                image out identically, so the seam falls on the same pixel. */}
            <div
              className="absolute inset-0 flex items-center justify-center"
              style={{ clipPath: `inset(0 ${100 - split}% 0 0)` }}
            >
              {/* eslint-disable-next-line @next/next/no-img-element -- a local
                  blob, not a build-time asset next/image can optimise. */}
              <img
                src={beforeSrc}
                alt="The original image"
                draggable={false}
                onError={() => setBeforeBroken(true)}
                className="max-h-full max-w-full select-none object-contain"
              />
            </div>

            <div
              aria-hidden
              className="pointer-events-none absolute inset-y-0 w-0.5 bg-white/80 shadow-[0_0_12px_rgb(0_0_0/0.6)]"
              style={{ left: `${split}%` }}
            >
              <span className="absolute top-1/2 left-1/2 flex h-8 w-8 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-white/90 text-[10px] font-bold text-black">
                ↔
              </span>
            </div>

            <span className="pointer-events-none absolute bottom-2 left-3 rounded-full bg-black/55 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-white/80">
              Before
            </span>
            <span className="pointer-events-none absolute right-3 bottom-2 rounded-full bg-black/55 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-white/80">
              After
            </span>
          </div>
          <p className="mt-2 text-center text-xs text-faint">
            Drag the handle across the image. Open{" "}
            <span className="text-muted">After</span> to zoom in.
          </p>
        </>
      )}

      {mode === "compare" && !canWipe && (
        <>
          <div className="grid gap-3 sm:grid-cols-2">
            {(
              [
                { src: beforeSrc, label: "Before", size: beforeSize, alt: "The original image" },
                { src: afterSrc, label: "After", size: afterSize, alt: afterAlt },
              ] as const
            ).map((pane) => (
              <div key={pane.label}>
                <div
                  className="relative h-56 w-full overflow-hidden rounded-2xl shadow-[inset_0_0_0_1px_rgb(var(--ink-rgb)/0.15)]"
                  style={
                    checkerboard
                      ? {
                          backgroundImage:
                            "repeating-conic-gradient(rgb(var(--ink-rgb) / 0.06) 0% 25%, transparent 0% 50%)",
                          backgroundSize: "18px 18px",
                        }
                      : { background: "rgb(0 0 0 / 0.28)" }
                  }
                >
                  <div className="absolute inset-0 flex items-center justify-center p-2">
                    {/* eslint-disable-next-line @next/next/no-img-element -- a
                        local blob or API stream, not a build-time asset. */}
                    <img
                      src={pane.src}
                      alt={pane.alt}
                      draggable={false}
                      onError={
                        pane.label === "Before"
                          ? () => setBeforeBroken(true)
                          : undefined
                      }
                      className="max-h-full max-w-full select-none object-contain"
                    />
                  </div>
                  <span className="pointer-events-none absolute bottom-2 left-3 rounded-full bg-black/55 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-white/80">
                    {pane.label}
                  </span>
                </div>
                <p className="mt-1.5 text-center font-mono text-xs tabular-nums text-faint">
                  {pane.size ? `${pane.size.width}x${pane.size.height}` : "…"}
                </p>
              </div>
            ))}
          </div>
          <p className="mt-1 text-center text-xs text-faint">
            The size changed, so these sit side by side. Open{" "}
            <span className="text-muted">After</span> to zoom in.
          </p>
        </>
      )}
    </div>
  );
}
