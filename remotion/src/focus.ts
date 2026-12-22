// Dim and blur the picture behind a card for a moment (issue #20, fx/overlays.py focus_event).
import { interpolate } from "remotion";
import type { Focus } from "./types";

/* CSS filter for the picture behind the cards (#20): none outside a focus moment. */
export const focusFilter = (focus: Focus | null | undefined, t: number): string | undefined => {
  const keys = focus?.keys ?? [];
  if (!focus || keys.length < 2) return undefined;
  const k = interpolate(t, keys.map((p) => p[0]), keys.map((p) => p[1]),
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return k > 0 ? `blur(${focus.blur * k}px) brightness(${1 - focus.dim * k})` : undefined;
};
