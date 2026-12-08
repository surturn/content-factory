import React from "react";
import { AbsoluteFill, spring, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Anton";
import { fitText } from "@remotion/layout-utils";

const { fontFamily, waitUntilDone } = loadFont("normal", { weights: ["400"], subsets: ["latin"] });
void waitUntilDone();

// Big words that sit behind the speaker. Each line (split on "\n") fits 80% of the width.
export const TextBehind: React.FC<{ text: string; frames: number; inFront: boolean; headTop: number; accent: string }> = ({ text, frames, inFront, headTop, accent }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const out = interpolate(f, [frames - 6, frames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const lines = text.toUpperCase().split("\n");
  const sizes = lines.map((line) => Math.min(250, fitText({ text: line, withinWidth: 864, fontFamily, fontWeight: "400" }).fontSize));
  const height = sizes.reduce((sum, s) => sum + s * 1.08, 0);
  // The head covers only the lowest quarter of the last line, so the words stay readable.
  const top = inFront ? 110 : Math.max(70, headTop * 1920 + sizes[sizes.length - 1] * 0.27 - height);
  return (
    <AbsoluteFill style={{ alignItems: "center", top, opacity: out }}>
      {lines.map((line, i) => {
        const k = spring({ frame: f - i * 5, fps, config: { damping: 15, stiffness: 140 } });
        return (
          <div key={i} style={{
            fontFamily, fontSize: sizes[i], lineHeight: 1.08, whiteSpace: "nowrap",
            color: i % 2 ? accent : "#f4f1ea",
            transform: `translateY(${(1 - k) * 90}px) scale(${0.9 + 0.1 * k})`, opacity: k,
            textShadow: inFront ? "0 6px 28px rgba(0,0,0,0.75)" : "0 0 40px rgba(0,0,0,0.35)",
          }}>{line}</div>
        );
      })}
    </AbsoluteFill>
  );
};
