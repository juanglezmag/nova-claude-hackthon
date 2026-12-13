"use client";

import { useCallback, useId, useState, useSyncExternalStore, type CSSProperties } from "react";

// Liquid glass: a clear pane that bends what is behind it at the edges, like a thick lens.
// The bend is an SVG displacement map used as a backdrop filter. Only Chromium draws it; Safari and Firefox get the same pane
// with the blur and the bright rim. When the device asks for less transparency or more contrast, it is solid white.

const SOLID =
  "[@media(prefers-reduced-transparency:reduce)]:bg-white! [@media(prefers-reduced-transparency:reduce)]:[backdrop-filter:none]! contrast-more:bg-white! contrast-more:[backdrop-filter:none]!";

const BEZEL = 26; // how far from the edge the glass bends, in px
const BEND = 44; // the strongest bend, in px

/** Draws the lens: red and green say how far each pixel looks inwards. Strong at the rim, nothing in the middle. */
function lensMap(w: number, h: number, radius: number): string {
  const s = 0.5;
  const cw = Math.max(1, Math.round(w * s));
  const ch = Math.max(1, Math.round(h * s));
  const canvas = document.createElement("canvas");
  canvas.width = cw;
  canvas.height = ch;
  const ctx = canvas.getContext("2d");
  if (!ctx) return "";
  const img = ctx.createImageData(cw, ch);
  const r = Math.min(radius, w / 2, h / 2);
  const bezel = Math.min(BEZEL, w / 2, h / 2);
  for (let j = 0; j < ch; j++) {
    for (let i = 0; i < cw; i++) {
      const x = (i + 0.5) / s - w / 2;
      const y = (j + 0.5) / s - h / 2;
      const qx = Math.abs(x) - (w / 2 - r);
      const qy = Math.abs(y) - (h / 2 - r);
      const corner = qx > 0 && qy > 0;
      const len = Math.hypot(qx, qy) || 1;
      const inside = r - (corner ? len : Math.max(qx, qy)); // distance to the nearest edge
      const nx = corner ? qx / len : qx > qy ? 1 : 0;
      const ny = corner ? qy / len : qx > qy ? 0 : 1;
      const t = Math.min(1, Math.max(0, 1 - inside / bezel));
      const m = t * t * t;
      const k = (j * cw + i) * 4;
      img.data[k] = 128 - Math.sign(x) * nx * m * 127;
      img.data[k + 1] = 128 - Math.sign(y) * ny * m * 127;
      img.data[k + 2] = 128;
      img.data[k + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  return canvas.toDataURL();
}

const never = () => () => {};
const bends = () => /Chrom(e|ium)\//.test(navigator.userAgent);

/**
 * The glass itself. Put it first inside a positioned box: it fills the box and sits behind the content.
 * `tint` is the white on top of it: more white, easier to read. `blur` in px.
 */
export function Glass({ radius, blur = 1.5, tint = "bg-white/35" }: { radius: number; blur?: number; tint?: string }) {
  const id = `lens${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const canBend = useSyncExternalStore(never, bends, () => false);
  const [lens, setLens] = useState<{ w: number; h: number; map: string } | null>(null);
  const measure = useCallback((el: HTMLSpanElement | null) => {
    if (!el) return;
    const ro = new ResizeObserver(() => {
      const w = el.offsetWidth;
      const h = el.offsetHeight;
      if (w && h) setLens({ w, h, map: lensMap(w, h, radius) });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [radius]);
  const on = canBend && lens?.map;
  const round = { borderRadius: radius };
  return (
    <span aria-hidden ref={canBend ? measure : undefined} className="pointer-events-none absolute inset-0 -z-10 block" style={round}>
      {on && (
        <svg className="absolute h-0 w-0" colorInterpolationFilters="sRGB">
          <filter id={id} filterUnits="userSpaceOnUse" x="0" y="0" width={lens.w} height={lens.h}>
            <feImage href={lens.map} x="0" y="0" width={lens.w} height={lens.h} preserveAspectRatio="none" result="map" />
            <feDisplacementMap in="SourceGraphic" in2="map" scale={BEND * 2} xChannelSelector="R" yChannelSelector="G" />
          </filter>
        </svg>
      )}
      <span
        className={`absolute inset-0 [backdrop-filter:blur(var(--blur))_var(--lens,blur(0px))_saturate(1.4)] ${tint} ${SOLID}`}
        style={{ ...round, "--blur": `${blur}px`, ...(on ? { "--lens": `url(#${id})` } : {}) } as CSSProperties}
      />
      {/* Depth: a soft inner glow and a shadow on the wallpaper. */}
      <span className="absolute inset-0 shadow-[inset_0_0_18px_rgba(255,255,255,.75),inset_0_-10px_22px_-14px_rgba(11,19,38,.35),0_18px_36px_-14px_rgba(11,19,38,.38),0_2px_5px_rgba(11,19,38,.12)]" style={round} />
      {/* The light on the rim. It turns with the pointer. */}
      <span
        className="absolute inset-0"
        style={{
          ...round,
          padding: 1.75,
          background: "linear-gradient(var(--light,135deg), #fff 4%, rgba(255,255,255,.25) 34%, rgba(11,19,38,.16) 56%, rgba(255,255,255,.35) 74%, #fff 97%)",
          mask: "linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0)",
        }}
      />
    </span>
  );
}
