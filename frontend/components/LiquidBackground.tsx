/**
 * The room behind the glass: drifting light, a ruled plane, and grain.
 *
 * Also carries the turbulence filter the panes sample for edge refraction. It
 * lives here, once, because an SVG filter must exist in the document for any
 * `backdrop-filter: url(#...)` referencing it to resolve.
 */
export default function LiquidBackground() {
  return (
    <>
      <div className="aurora" aria-hidden>
        <span className="aurora-blob aurora-blob--rose" />
        <span className="aurora-blob aurora-blob--violet" />
        <span className="aurora-blob aurora-blob--cyan" />
      </div>
      <div className="grid-floor" aria-hidden />
      <div className="grain" aria-hidden />

      <svg width="0" height="0" aria-hidden className="absolute">
        <defs>
          <filter id="liquid-refraction" colorInterpolationFilters="sRGB">
            <feTurbulence
              type="fractalNoise"
              baseFrequency="0.009 0.014"
              numOctaves="2"
              seed="11"
              result="turbulence"
            />
            <feGaussianBlur in="turbulence" stdDeviation="4" result="soft" />
            <feDisplacementMap
              in="SourceGraphic"
              in2="soft"
              scale="26"
              xChannelSelector="R"
              yChannelSelector="G"
            />
          </filter>
        </defs>
      </svg>
    </>
  );
}
