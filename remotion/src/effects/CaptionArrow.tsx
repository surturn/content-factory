// The outro (issue #21): a line like "SOURCES IN THE CAPTION" and a hand-drawn arrow down to
// where the post caption sits. Geometry comes from fx/overlays.py arrow_path, in frame pixels.
import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Inter";
import { fitText } from "@remotion/layout-utils";

const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["latin"] });
const SHADOW = "0 4px 18px rgba(0,0,0,0.85), 0 0 4px rgba(0,0,0,0.9)";   // the captions' shadow
const BOB = 6;          // px
const BOB_SECONDS = 1.2;

type P = [number, number];
export const CaptionArrow: React.FC<{
  text: string; curve: P[]; head: P[]; textBox: [number, number, number, number];
  size: number; draw: number; accent: string;
}> = ({ text, curve, head, textBox, size, draw, accent }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const p = Math.min(1, t / draw);
  const bob = p < 1 ? 0 : Math.sin(((t - draw) / BOB_SECONDS) * 2 * Math.PI) * BOB;
  const [x0, y0, x1, y1] = textBox;
  // A long line shrinks to fit the box; it never grows past `size`.
  const fit = Math.min(size, fitText({ text, withinWidth: x1 - x0, fontFamily, fontWeight: 800 }).fontSize);
  const [c0, c1, c2, c3] = curve;
  return (
    <AbsoluteFill style={{ transform: `translateY(${bob}px)`, opacity: Math.min(1, t / 0.15) }}>
      <div style={{
        position: "absolute", left: x0, top: y0, width: x1 - x0, height: y1 - y0,
        display: "flex", alignItems: "center", justifyContent: "center", whiteSpace: "nowrap",
        fontFamily, fontWeight: 800, fontSize: fit, color: "#fff", textShadow: SHADOW,
      }}>{text}</div>
      <svg width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0, overflow: "visible",
        filter: "drop-shadow(0 4px 10px rgba(0,0,0,0.6))" }}>
        <path d={`M ${c0.join(" ")} C ${c1.join(" ")} ${c2.join(" ")} ${c3.join(" ")}`} pathLength={1}
          fill="none" stroke={accent} strokeWidth={12} strokeLinecap="round"
          style={{ strokeDasharray: 1, strokeDashoffset: 1 - p }} />
        {p >= 1 && (
          <polyline points={head.map((q) => q.join(",")).join(" ")} fill="none" stroke={accent}
            strokeWidth={12} strokeLinecap="round" strokeLinejoin="round" />
        )}
      </svg>
    </AbsoluteFill>
  );
};
