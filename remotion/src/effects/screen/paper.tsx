// Ported to Remotion from HyperFrames (Apache-2.0), components torn-paper-rip and
// paper-collage-reveal; sources and LICENSE in vendor/hyperframes/. Changed for
// 1080x1920 and driven by the frame number instead of a GSAP timeline.
// Pinned commit in vendor/REGISTRY.md.
import React from "react";
import { AbsoluteFill, Img, interpolate, random, staticFile } from "remotion";
import { Shot, clamp, useFx, useT } from "./kit";

const ROWS = 180;
// Value noise over 0..1 with smooth steps between knots, the same every frame.
const noise = (seed: string, knots: number) => (v: number) => {
  const f = v * knots, i = Math.min(knots - 1, Math.floor(f));
  const u = (f - i) * (f - i) * (3 - 2 * (f - i));
  const k = (n: number) => random(`${seed}${n}`) * 2 - 1;
  return k(i) + (k(i + 1) - k(i)) * u;
};
const wander = noise("wander", 6), core = noise("core", 14);
const EDGE = Array.from({ length: ROWS + 1 }, (_, r) => {
  const v = r / ROWS;
  return {
    y: v * 1920,
    x: (v - 0.5) * 60 + wander(v) * 46 + (random(`fibre${r}`) * 2 - 1) * 5,
    rim: 26 + core(v) * 12 + (random(`rim${r}`) * 2 - 1) * 5,
  };
});
// The paper resists for a moment, then gives way.
const give = (p: number) => (p < 0.3 ? 0.2 * (p / 0.3) ** 2 : 0.2 + 0.8 * (1 - (1 - (p - 0.3) / 0.7) ** 3));

export const TearAway: React.FC = () => {
  const { f, at } = useT();
  const { still } = useFx();
  const e = give(at(4, 32));
  const bx = -130 + 1340 * e;
  const shape = (rim: boolean) =>
    `polygon(1080px 0px, 1080px 1920px, ${[...EDGE].reverse().map((r) => `${bx + r.x - (rim ? r.rim : 0)}px ${r.y}px`).join(", ")})`;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Shot style={{ transform: `scale(${interpolate(f, [4, 36], [1.1, 1], clamp)})` }} />
      {/* Shadow and clip sit on different elements, or the clip eats the shadow. */}
      <AbsoluteFill style={{ transform: `translateX(${32 * e}px) rotate(${1.5 * e}deg)`, transformOrigin: "100% 100%", filter: e > 0 ? `drop-shadow(0 ${22 * e}px ${40 * e}px rgba(0,0,0,.4))` : undefined }}>
        {e > 0 && <AbsoluteFill style={{ background: "#f6f1e7", clipPath: shape(true) }} />}
        <AbsoluteFill style={{ clipPath: e > 0 ? shape(false) : undefined }}><Img src={staticFile(still as string)} style={{ width: "100%", height: "100%" }} /></AbsoluteFill>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const TONES = ["#f3ecda", "#b08350", "#fffdf8"];
const COLS = 2, LINES = 4;
const SCRAPS = Array.from({ length: COLS * LINES }, (_, i) => {
  const w = 1080 / COLS, h = 1920 / LINES, over = 40;
  const x = (i % COLS) * w - over, y = Math.floor(i / COLS) * h - over;
  // Each side wanders, so no edge runs straight.
  const W = w + over * 2, H = h + over * 2, steps = 8, amp = 16;
  const sides = [[0, 0, W, 0], [W, 0, W, H], [W, H, 0, H], [0, H, 0, 0]];
  const poly = sides.flatMap(([ax, ay, bx, by], s) =>
    Array.from({ length: steps }, (_, k) => {
      const t = (k === 0 ? 0 : k + (random(`t${i}${s}${k}`) - 0.5) * 0.6) / steps;
      const d = (random(`d${i}${s}${k}`) * 2 - 1) * amp;
      return `${ax + (bx - ax) * t + (ay === by ? 0 : d)}px ${ay + (by - ay) * t + (ay === by ? d : 0)}px`;
    })).join(", ");
  const angle = Math.atan2(y + H / 2 - 960, x + W / 2 - 540);
  return { x, y, W, H, poly, angle, tone: TONES[Math.floor(random(`tone${i}`) * 3)], turn: (8 + random(`r${i}`) * 7) * (random(`s${i}`) < 0.5 ? -1 : 1) };
});
// Scraps leave in a shuffled order.
const ORDER = [...SCRAPS.keys()].sort((a, b) => random(`o${a}`) - random(`o${b}`));

export const PaperScraps: React.FC = () => {
  const { at } = useT();
  return (
    <AbsoluteFill style={{ isolation: "isolate" }}>
      <Shot />
      {SCRAPS.map((s, i) => {
        const start = 6 + ORDER.indexOf(i) * 4;
        const p = at(start, start + 14);
        const out = p * p, hop = (1 - (1 - p) ** 2) * 90;
        return (
          <div key={i} style={{
            position: "absolute", left: s.x, top: s.y, width: s.W, height: s.H, zIndex: SCRAPS.length - ORDER.indexOf(i),
            transform: `translate(${Math.cos(s.angle) * out * 1400 - Math.sin(s.angle) * hop}px, ${Math.sin(s.angle) * out * 2300 - hop}px) rotate(${s.turn * out}deg)`,
            filter: `drop-shadow(0 ${3 + p * 26}px ${4 + p * 30}px rgba(20,14,6,${0.42 - p * 0.14}))`,
          }}>
            <div style={{ width: "100%", height: "100%", background: s.tone, clipPath: `polygon(${s.poly})` }}>
              <svg width="100%" height="100%" style={{ mixBlendMode: "multiply", opacity: 0.35 }}>
                <filter id={`g${i}`}><feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="3" seed={41 + i} /><feColorMatrix type="saturate" values="0" /></filter>
                <rect width="100%" height="100%" filter={`url(#g${i})`} />
              </svg>
            </div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
