import { interpolate } from "remotion";
import type { Fx } from "../types";

// A fast push in and back, under half a second. Returns the extra scale for this frame.
export const zoomThrough = (frame: number, fps: number, effects: Fx[]) => {
  const t = frame / fps;
  const e = effects.find((x) => x.name === "zoom-through" && t >= x.start && t < x.end);
  if (!e) return 1;
  return interpolate(t, [e.start, (e.start + e.end) / 2, e.end], [1, 1.35, 1]);
};
