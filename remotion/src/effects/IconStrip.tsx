// The icon strip and open-loop ring (issue #16): black icons pop in on their words on a light pill
// just above the captions; a red ring at its right end spins while a question is open.
import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import type { LoopEv, StripEv } from "../types";
import { BAND_H, BAND_TOP, CY, GAP, ICON, INK, PAD, PILL, RED, RING, STROKE, iconsIn, layout, ringAt } from "./strip";

export const IconStrip: React.FC<{ strip?: StripEv | null; loop?: LoopEv | null; accent?: string }> = ({ strip, loop, accent }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const L = layout(strip, loop, t);
  if (!L.showStrip && !L.showRing) return null;
  const pops = iconsIn(strip, t);
  const ring = ringAt(loop, t), r = RING / 2 - STROKE / 2;
  return (
    <AbsoluteFill style={{ opacity: L.fade }}>
      {L.showStrip && strip && (
        <div style={{ position: "absolute", left: L.left, top: BAND_TOP, width: L.pillW, height: BAND_H,
          borderRadius: BAND_H / 2, background: PILL, boxShadow: "0 16px 40px rgba(0,0,0,0.35)" }}>
          {strip.items.map((it, i) => pops[i] > 0 && (
            <div key={i} style={{ position: "absolute", left: PAD + i * (ICON + GAP), top: 14, width: ICON,
              transform: `scale(${pops[i]})`, transformOrigin: "50% 60%", textAlign: "center" }}>
              <div style={{ width: ICON, height: ICON, color: INK }}
                dangerouslySetInnerHTML={{ __html: strip.svgs[it.icon].replace("<svg ", '<svg width="100%" height="100%" ') }} />
              <div style={{ fontFamily: "Consolas, 'Courier New', monospace", fontSize: 22, fontWeight: 700,
                color: "#4A4D52", letterSpacing: 1, marginTop: 2, whiteSpace: "nowrap" }}>{it.label}</div>
            </div>
          ))}
        </div>
      )}
      {L.showRing && (
        <svg width={RING} height={RING} viewBox={`0 0 ${RING} ${RING}`} style={{ position: "absolute",
          left: L.ringX - RING / 2, top: CY - RING / 2, opacity: ring.opacity, overflow: "visible",
          transform: `scale(${ring.scale})`, filter: "drop-shadow(0 6px 14px rgba(0,0,0,0.45))" }}>
          <circle cx={RING / 2} cy={RING / 2} r={r} fill="none" stroke={accent ?? RED} strokeWidth={STROKE}
            strokeLinecap="round" pathLength={360} strokeDasharray={`${ring.arc} 360`}
            transform={`rotate(${ring.rot} ${RING / 2} ${RING / 2})`} />
        </svg>
      )}
    </AbsoluteFill>
  );
};
