// A viewer's question between spoken lines (issue #19): a grey incoming-message bubble with a
// small VIEWER label, so it reads as another person without filming one.
import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Inter";

const { fontFamily } = loadFont("normal", { weights: ["600", "700"], subsets: ["latin"] });
export const BUBBLE = "#E9E9EB";

export const Interjection: React.FC<{ text: string; frames: number; accent?: string }> = ({ text, frames, accent }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const k = spring({ frame: f, fps, config: { damping: 13, stiffness: 190 } });
  const out = interpolate(f, [frames - 6, frames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ opacity: out }}>
      <div style={{
        position: "absolute", left: "8%", top: 845, maxWidth: "72%",
        transform: `scale(${0.6 + 0.4 * k}) rotate(${-2 * (1 - k)}deg)`, transformOrigin: "0% 100%",
        opacity: Math.min(1, k * 2),
      }}>
        <div style={{
          position: "absolute", bottom: "100%", left: 6, marginBottom: 12, fontFamily, fontWeight: 600,
          fontSize: 24, letterSpacing: 3, color: accent ?? "#8B9097",
        }}>VIEWER</div>
        <div style={{
          position: "relative", background: BUBBLE, color: "#111111", fontFamily, fontWeight: 700,
          fontSize: 56, lineHeight: 1.15, padding: "28px 40px", borderRadius: 44,
          boxShadow: "0 18px 40px rgba(0,0,0,0.35)",
        }}>
          {text}
          {/* the tail, bottom left */}
          <svg width={40} height={34} viewBox="0 0 40 34" style={{ position: "absolute", left: -8, bottom: -4 }}>
            <path d="M 18 0 C 18 18 10 28 0 34 C 18 34 32 28 40 14 Z" fill={BUBBLE} />
          </svg>
        </div>
      </div>
    </AbsoluteFill>
  );
};
