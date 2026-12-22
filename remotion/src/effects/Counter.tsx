import React from "react";
import { AbsoluteFill, spring, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Inter";

const { fontFamily } = loadFont("normal", { weights: ["600", "800"], subsets: ["latin"] });

// Text of the last step at or before t (film seconds). steps come from fx/overlays.py.
export const stepAt = (steps: [number, string][], t: number): string => {
  let text = steps[0]?.[1] ?? "";
  for (const [t0, s] of steps) {
    if (t0 > t) break;
    text = s;
  }
  return text;
};

// A number that counts up and lands on the spoken word. Same slot and card as FloatingCard.
export const Counter: React.FC<{
  steps: [number, string][]; label?: string; start: number; frames: number; accent: string;
}> = ({ steps, label, start, frames, accent }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const k = spring({ frame: f, fps, config: { damping: 14, stiffness: 170 } });
  const out = interpolate(f, [frames - 8, frames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ alignItems: "flex-start", justifyContent: "flex-start", padding: "9% 0 0 8%", opacity: out }}>
      <div style={{
        fontFamily, color: "#fff", padding: "30px 42px", borderRadius: 34, maxWidth: 860,
        background: "rgba(18,20,28,0.62)", border: "1px solid rgba(255,255,255,0.18)",
        backdropFilter: "blur(18px)", boxShadow: "0 30px 70px rgba(0,0,0,0.5)",
        transform: `translateY(${(1 - k) * 120 + Math.sin(f / 18) * 6}px) rotate(${-2 * k}deg)`, opacity: k,
      }}>
        {label ? <div style={{ fontWeight: 600, fontSize: 32, color: accent, letterSpacing: 2 }}>{label.toUpperCase()}</div> : null}
        <div style={{ fontWeight: 800, fontSize: 120, lineHeight: 1.05, fontVariantNumeric: "tabular-nums" }}>
          {stepAt(steps, start + f / fps)}
        </div>
      </div>
    </AbsoluteFill>
  );
};
