// A verdict stamp on a demo or claim (issue #23): VERIFIED, UNVERIFIED, SATIRE or OPINION, slammed
// onto the top right so viewers know how far what they see was checked. Mirrored in fx/lemo/kit.js
// drawVerdict. The right edge, not the centre, is anchored: a long verdict at 54 px is ~460 px wide.
import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Inter";

const { fontFamily } = loadFont("normal", { weights: ["600", "800"], subsets: ["latin"] });
export const STAMP = { right: 1030, cy: 360, tilt: -6, land: 0.25, fade: 0.2 };

export const Verdict: React.FC<{ verdict: string; colour: string; note?: string; frames: number }> = ({ verdict, colour, note, frames }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const land = STAMP.land * fps;
  const scale = interpolate(f, [0, land], [1.6, 1], { easing: Easing.in(Easing.quad), extrapolateRight: "clamp" });
  const shake = f >= land && f < land + 2 ? (f - land < 1 ? 5 : -5) : 0;   // two frames on landing
  const opacity = Math.min(interpolate(f, [0, 3], [0, 1], { extrapolateRight: "clamp" }),
    interpolate(f, [frames - STAMP.fade * fps, frames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  return (
    <AbsoluteFill style={{ opacity }}>
      <div style={{
        position: "absolute", right: 1080 - STAMP.right, top: STAMP.cy,
        transform: `translate(${shake}px, -50%) rotate(${STAMP.tilt}deg) scale(${scale})`, transformOrigin: "50% 50%",
        border: `6px solid ${colour}`, borderRadius: 14, background: "rgba(11,12,14,0.85)",
        padding: "14px 26px", textAlign: "center", color: colour, fontFamily,
        boxShadow: "0 14px 34px rgba(0,0,0,0.45)",
      }}>
        <div style={{ fontWeight: 800, fontSize: 54, letterSpacing: 4, lineHeight: 1 }}>{verdict}</div>
        {note ? <div style={{ fontWeight: 600, fontSize: 24, letterSpacing: 2, marginTop: 8 }}>{note}</div> : null}
      </div>
    </AbsoluteFill>
  );
};
