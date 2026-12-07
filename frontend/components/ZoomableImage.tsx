"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Maximize2, Minus, Plus } from "lucide-react";

type Props = {
  src: string;
  alt: string;
  /** Draw a checkerboard behind the image, so transparency reads as transparent. */
  checkerboard?: boolean;
  /** Height of the viewport the image is fitted into. */
  heightClass?: string;
  onError?: () => void;
};

const MIN_SCALE = 1;
const MAX_SCALE = 8;
const WHEEL_SENSITIVITY = 0.0015;

function clamp(value: number, low: number, high: number): number {
  return Math.min(Math.max(value, low), high);
}

/**
 * An image you can zoom into and pan around.
 *
 * At scale 1 the image is fitted to the viewport, so "fit" is always a
 * meaningful view no matter the picture's dimensions. Zooming follows the
 * pointer rather than the centre: the pixel under the cursor stays put, which
 * is the only behaviour that lets you inspect a particular spot.
 *
 * The live view is mirrored into refs because the wheel and pointer handlers
 * need the current scale synchronously. Reading it out of a state updater
 * would work until StrictMode double-invoked the updater and zoomed twice.
 *
 * There is no reset-on-new-image effect: callers pass `key={src}`, so a
 * different picture mounts a fresh component with a fresh view.
 */
export default function ZoomableImage({
  src,
  alt,
  checkerboard = false,
  heightClass = "h-80",
  onError,
}: Props) {
  const viewportRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(MIN_SCALE);
  const [offset, setOffset] = useState({ x: 0, y: 0 });

  const scaleRef = useRef(MIN_SCALE);
  const offsetRef = useRef({ x: 0, y: 0 });
  const dragRef = useRef<{ x: number; y: number; ox: number; oy: number } | null>(
    null,
  );

  const applyView = useCallback(
    (nextScale: number, nextOffset: { x: number; y: number }) => {
      scaleRef.current = nextScale;
      offsetRef.current = nextOffset;
      setScale(nextScale);
      setOffset(nextOffset);
    },
    [],
  );

  const reset = useCallback(
    () => applyView(MIN_SCALE, { x: 0, y: 0 }),
    [applyView],
  );

  /** Zoom about a point given in viewport coordinates. */
  const zoomAbout = useCallback(
    (requested: number, pointX: number, pointY: number) => {
      const current = scaleRef.current;
      const target = clamp(requested, MIN_SCALE, MAX_SCALE);
      if (target === current) return;
      if (target === MIN_SCALE) {
        applyView(MIN_SCALE, { x: 0, y: 0 });
        return;
      }
      const ratio = target / current;
      const position = offsetRef.current;
      applyView(target, {
        x: pointX - (pointX - position.x) * ratio,
        y: pointY - (pointY - position.y) * ratio,
      });
    },
    [applyView],
  );

  const zoomByStep = useCallback(
    (factor: number) => {
      const box = viewportRef.current?.getBoundingClientRect();
      zoomAbout(
        scaleRef.current * factor,
        box ? box.width / 2 : 0,
        box ? box.height / 2 : 0,
      );
    },
    [zoomAbout],
  );

  // Registered manually because React marks wheel listeners passive, and a
  // passive listener cannot preventDefault the page scroll.
  useEffect(() => {
    const viewport = viewportRef.current;
    if (!viewport) return;

    function handleWheel(event: WheelEvent) {
      event.preventDefault();
      const box = viewport!.getBoundingClientRect();
      zoomAbout(
        scaleRef.current * Math.exp(-event.deltaY * WHEEL_SENSITIVITY),
        event.clientX - box.left,
        event.clientY - box.top,
      );
    }

    viewport.addEventListener("wheel", handleWheel, { passive: false });
    return () => viewport.removeEventListener("wheel", handleWheel);
  }, [zoomAbout]);

  function startPan(event: React.PointerEvent) {
    if (scaleRef.current === MIN_SCALE) return;
    dragRef.current = {
      x: event.clientX,
      y: event.clientY,
      ox: offsetRef.current.x,
      oy: offsetRef.current.y,
    };
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function pan(event: React.PointerEvent) {
    const drag = dragRef.current;
    if (!drag) return;
    applyView(scaleRef.current, {
      x: drag.ox + (event.clientX - drag.x),
      y: drag.oy + (event.clientY - drag.y),
    });
  }

  function endPan(event: React.PointerEvent) {
    dragRef.current = null;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
  }

  const zoomed = scale > MIN_SCALE;

  return (
    <div className="w-full">
      <div
        ref={viewportRef}
        onPointerDown={startPan}
        onPointerMove={pan}
        onPointerUp={endPan}
        onPointerCancel={endPan}
        onDoubleClick={() => (zoomed ? reset() : zoomByStep(2))}
        className={`relative w-full touch-none overflow-hidden rounded-2xl shadow-[inset_0_0_0_1px_rgb(var(--ink-rgb)/0.15)] ${heightClass} ${
          zoomed ? "cursor-grab active:cursor-grabbing" : "cursor-zoom-in"
        }`}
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
        <div
          className="absolute inset-0 flex items-center justify-center"
          style={{
            transform: `translate(${offset.x}px, ${offset.y}px) scale(${scale})`,
            transformOrigin: "0 0",
          }}
        >
          {/* eslint-disable-next-line @next/next/no-img-element -- a local blob
              or API stream, not a build-time asset next/image can optimise. */}
          <img
            src={src}
            alt={alt}
            draggable={false}
            onError={onError}
            className="max-h-full max-w-full select-none object-contain"
          />
        </div>
      </div>

      <div className="mt-2 flex items-center justify-center gap-1.5">
        <button
          type="button"
          onClick={() => zoomByStep(1 / 1.5)}
          disabled={!zoomed}
          aria-label="Zoom out"
          className="btn-ghost flex h-8 w-8 items-center justify-center text-muted transition-colors hover:text-foreground disabled:opacity-30"
        >
          <Minus size={14} aria-hidden />
        </button>
        <span className="w-14 text-center font-mono text-xs tabular-nums text-faint">
          {Math.round(scale * 100)}%
        </span>
        <button
          type="button"
          onClick={() => zoomByStep(1.5)}
          disabled={scale >= MAX_SCALE}
          aria-label="Zoom in"
          className="btn-ghost flex h-8 w-8 items-center justify-center text-muted transition-colors hover:text-foreground disabled:opacity-30"
        >
          <Plus size={14} aria-hidden />
        </button>
        <button
          type="button"
          onClick={reset}
          disabled={!zoomed}
          aria-label="Fit to view"
          title="Fit to view"
          className="btn-ghost flex h-8 w-8 items-center justify-center text-muted transition-colors hover:text-foreground disabled:opacity-30"
        >
          <Maximize2 size={13} aria-hidden />
        </button>
      </div>
    </div>
  );
}
