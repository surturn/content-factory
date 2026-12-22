// The icon strip and open-loop ring (issue #16): layout and ring state by time. Pure maths, shared
// by IconStrip.tsx and mirrored in fx/lemo/kit.js. States come from fx/overlays.py loop_timeline;
// nothing here decides a state, it only looks one up.
import type { LoopEv, StripEv } from "../types";

export const BAND_TOP = 1020, BAND_H = 150, CY = BAND_TOP + BAND_H / 2;   // just above the captions
export const ICON = 96, GAP = 36, PAD = 48, RING = 120, RING_GAP = 24, STROKE = 14, POP = 0.3;
export const PILL = "#F2F0EA", INK = "#111111", RED = "#FF3B30";

const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = (v: number) => 1 - Math.pow(1 - clamp(v), 3);

export const loopAt = (loop: LoopEv | null | undefined, t: number) => {
  let hit = { state: "hidden", since: 0 };
  for (const e of loop?.timeline ?? []) if (t >= e.t) hit = { state: e.state, since: t - e.t };
  return hit;
};

/* How far each icon has popped in (0..1) at t. */
export const iconsIn = (strip: StripEv | null | undefined, t: number) =>
  (strip?.items ?? []).map((it) => ease((t - it.t) / POP));

export const layout = (strip: StripEv | null | undefined, loop: LoopEv | null | undefined, t: number) => {
  const showStrip = !!strip && t >= strip.start && t <= strip.end;
  const showRing = !!loop && loopAt(loop, t).state !== "hidden" && t <= loop.end;
  const n = showStrip ? iconsIn(strip, t).reduce((a, b) => a + b, 0) : 0;
  const pillW = showStrip ? n * ICON + Math.max(0, n - 1) * GAP + 2 * PAD : 0;
  const group = pillW + (showRing ? (showStrip ? RING_GAP : 0) + RING : 0);
  const left = (1080 - group) / 2;
  return { showStrip, showRing, left, pillW, ringX: showStrip ? left + pillW + RING_GAP + RING / 2 : 540,
    fade: strip ? clamp((strip.end - t) / 0.3) : 1 };
};

/* The ring at t: how much of the circle is drawn (degrees), its turn, scale and opacity. */
export const ringAt = (loop: LoopEv | null | undefined, t: number) => {
  const { state, since } = loopAt(loop, t);
  const tl = loop?.timeline ?? [];
  const at = (s: string) => tl.find((e) => e.state === s)?.t;
  const spinFrom = at("spinning") ?? 0, closeAt = at("closing") ?? t;
  const spun = -90 + (360 * Math.max(0, Math.min(t, closeAt) - spinFrom)) / 1.2;
  switch (state) {
    case "opening": return { arc: 300 * ease(since / 0.4), rot: -90, scale: 1, opacity: 1 };
    case "spinning": return { arc: 300, rot: spun, scale: 1, opacity: 1 };
    case "closing": return { arc: 300 + 60 * ease(since / 0.4), rot: spun, scale: 1 + 0.15 * Math.sin(Math.PI * clamp(since / 0.4)), opacity: 1 };
    case "closed": return { arc: 360, rot: spun, scale: 1, opacity: 1 };
    case "gone": return { arc: 360, rot: spun, scale: 1, opacity: 1 - clamp(since / 0.3) };
    default: return { arc: 0, rot: -90, scale: 1, opacity: 0 };
  }
};
