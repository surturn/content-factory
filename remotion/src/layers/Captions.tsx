import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont as loadSans } from "@remotion/google-fonts/Inter";
import { loadFont as loadSerif } from "@remotion/google-fonts/PlayfairDisplay";
import type { Cue } from "../types";

const sans = loadSans("normal", { weights: ["800"], subsets: ["latin"] }).fontFamily;
const serif = loadSerif("italic", { weights: ["700"], subsets: ["latin"] }).fontFamily;

// Safe zone: 80% wide, bottom edge at 72% of the height, higher when a footage layout needs it. The spoken word takes the accent colour.
// No captions from `until` on: the caption-arrow's line repeats what is said (#21).
export const Captions: React.FC<{ cues: Cue[]; accent: string; bottomAt?: number; until?: number }> = ({ cues, accent, bottomAt = 1382, until }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  if (until !== undefined && t >= until - 1e-3) return null;
  const cue = cues.find((c) => t >= c.start && t < c.end);
  if (!cue) return null;
  const spoken = cue.words.filter((w) => w.t <= t).length - 1;
  return (
    <AbsoluteFill>
      <div style={{
        position: "absolute", left: "10%", width: "80%", bottom: 1920 - bottomAt,
        display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "baseline", columnGap: 22,
        lineHeight: 1.18, textShadow: "0 4px 18px rgba(0,0,0,0.85), 0 0 4px rgba(0,0,0,0.9)",
      }}>
        {cue.words.map((w, i) => (
          <span key={i} style={{
            fontFamily: w.em ? serif : sans, fontStyle: w.em ? "italic" : "normal",
            fontWeight: w.em ? 700 : 800, fontSize: w.em ? 90 : 78,
            // A tagged word (#18) lights up in its colour; a tagged emphasis word keeps it.
            color: i === spoken ? (w.color ?? accent) : (w.em && w.color ? w.color : "#fff"),
          }}>{w.em ? w.text : w.text.toUpperCase()}</span>
        ))}
      </div>
    </AbsoluteFill>
  );
};
