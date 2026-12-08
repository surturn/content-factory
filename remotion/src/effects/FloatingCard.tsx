import React from "react";
import { AbsoluteFill, spring, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Inter";

const { fontFamily } = loadFont("normal", { weights: ["600", "800"], subsets: ["latin"] });

// Frosted card: first line is the small label, the rest is the headline.
export const FloatingCard: React.FC<{ text: string; frames: number; accent: string }> = ({ text, frames, accent }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const k = spring({ frame: f, fps, config: { damping: 14, stiffness: 170 } });
  const out = interpolate(f, [frames - 8, frames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const [label, ...rest] = text.split("\n");
  return (
    <AbsoluteFill style={{ alignItems: "flex-start", justifyContent: "flex-start", padding: "9% 0 0 8%", opacity: out }}>
      <div style={{
        fontFamily, color: "#fff", padding: "30px 42px", borderRadius: 34, maxWidth: 760,
        background: "rgba(18,20,28,0.62)", border: "1px solid rgba(255,255,255,0.18)",
        backdropFilter: "blur(18px)", boxShadow: "0 30px 70px rgba(0,0,0,0.5)",
        transform: `translateY(${(1 - k) * 120 + Math.sin(f / 18) * 6}px) rotate(${-2 * k}deg)`, opacity: k,
      }}>
        <div style={{ fontWeight: 600, fontSize: 32, color: accent, letterSpacing: 2 }}>{label.toUpperCase()}</div>
        <div style={{ fontWeight: 800, fontSize: 62, lineHeight: 1.1 }}>{rest.join(" ")}</div>
      </div>
    </AbsoluteFill>
  );
};
