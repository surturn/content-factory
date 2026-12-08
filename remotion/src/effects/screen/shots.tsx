// Effects applied to the speaker's own footage.
import React from "react";
import { AbsoluteFill, random } from "remotion";
import { Grain, Photo, Shot, Vignette, useFx, useT } from "./kit";

export const OldTv: React.FC = () => {
  const { f, at } = useT();
  const pull = at(4, 40, 1.9, 1);
  const flick = 0.93 + random(`tv${f}`) * 0.1;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#2a2018 62%, #140e0a 62%)" }}>
      <AbsoluteFill style={{ transform: `scale(${pull})`, transformOrigin: "50% 45%" }}>
        <div style={{ position: "absolute", left: 90, top: 470, width: 900, height: 900, borderRadius: 60, background: "linear-gradient(145deg,#6b4a2f,#3a2616)", boxShadow: "0 50px 90px rgba(0,0,0,.7)" }}>
          <div style={{ position: "absolute", left: 50, top: 50, width: 640, height: 800, borderRadius: "46px / 60px", overflow: "hidden", background: "#000", boxShadow: "0 0 0 14px #17110c" }}>
            <Shot style={{ filter: `saturate(.7) contrast(1.25) brightness(${flick})`, transform: "scale(1.04)" }} />
            <AbsoluteFill style={{ background: "repeating-linear-gradient(rgba(0,0,0,.38) 0 3px, transparent 3px 7px)" }} />
            <AbsoluteFill style={{ background: "linear-gradient(transparent, rgba(255,255,255,.13), transparent)", height: 160, top: (f * 14) % 960 - 160 }} />
            <AbsoluteFill style={{ boxShadow: "inset 0 0 130px rgba(0,0,0,.85)" }} />
          </div>
          {[170, 320].map((y) => <div key={y} style={{ position: "absolute", right: 45, top: y, width: 100, height: 100, borderRadius: 50, background: "radial-gradient(circle at 35% 35%,#c9b49a,#5a4632)" }} />)}
        </div>
      </AbsoluteFill>
      <Grain opacity={0.25} />
    </AbsoluteFill>
  );
};

export const GloomyRewind: React.FC = () => {
  const { f, pop } = useT();
  const { from } = useFx();
  const k = pop(2, 200);
  const jump = (random(`j${f}`) - 0.5) * 10;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill style={{ transform: `translateY(${jump}px) scale(1.03)` }}>
        <Shot frame={Math.max(0, from - 1 - f * 3)} style={{ filter: "grayscale(.85) sepia(.25) contrast(1.25) brightness(.72)" }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "repeating-linear-gradient(rgba(0,0,0,.28) 0 2px, transparent 2px 6px)" }} />
      <div style={{ position: "absolute", left: (random(`s${f}`) * 1080), top: 0, width: 3, height: 1920, background: "rgba(255,255,255,.35)" }} />
      <Vignette strength={0.92} />
      <Grain opacity={0.6} />
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
        <div style={{ width: 330, height: 330, borderRadius: 165, background: "rgba(0,0,0,.5)", border: "10px solid rgba(255,255,255,.92)", display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${k * (1 + Math.sin(f / 5) * 0.035)})` }}>
          <svg width="210" height="140" viewBox="0 0 210 140" fill="rgba(255,255,255,.95)"><path d="M100 0 L0 70 L100 140 Z" /><path d="M205 0 L105 70 L205 140 Z" /></svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// The shot shows through a middle band that opens; top and bottom edges are curved.
export const OpeningArc: React.FC = () => {
  const { at } = useT();
  const p = at(4, 46);
  const e = p * p * (3 - 2 * p);
  const half = 130 + e * 1180;
  const bow = 220 * (1 - e * 0.4);
  const top = 960 - half, bottom = 960 + half;
  const d = `M0 ${top} Q540 ${top - bow} 1080 ${top} L1080 ${bottom} Q540 ${bottom + bow} 0 ${bottom} Z`;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill style={{ clipPath: `path('${d}')` }}>
        <Shot style={{ transform: `scale(${1.15 - e * 0.15})` }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// The same shot in frames of different sizes, set as one collage.
export const SizeVariety: React.FC = () => {
  const { pop, at } = useT();
  const { n } = useFx();
  const frames = [
    { x: 40, y: 60, w: 620, h: 780, z: 1.0, r: -2 }, { x: 690, y: 120, w: 350, h: 420, z: 2.2, r: 3 },
    { x: 690, y: 570, w: 350, h: 560, z: 1.4, r: -3 }, { x: 40, y: 870, w: 300, h: 380, z: 2.6, r: 3 },
    { x: 360, y: 870, w: 310, h: 640, z: 1.1, r: -1 }, { x: 40, y: 1280, w: 300, h: 580, z: 1.8, r: -3 },
    { x: 690, y: 1160, w: 350, h: 350, z: 3.0, r: 2 }, { x: 360, y: 1540, w: 680, h: 320, z: 1.5, r: 1 },
  ];
  return (
    <AbsoluteFill style={{ background: "#111318", transform: `scale(${at(0, n, 1, 1.05)})` }}>
      {frames.map((c, i) => {
        const k = pop(i * 5, 180);
        return (
          <div key={i} style={{ position: "absolute", left: c.x, top: c.y, width: c.w, height: c.h, overflow: "hidden", border: "10px solid #f4f1ea", boxShadow: "0 24px 50px rgba(0,0,0,.55)", transform: `scale(${k}) rotate(${c.r}deg)` }}>
            <Shot style={{ transform: `scale(${c.z})`, transformOrigin: "50% 38%", filter: i % 3 === 2 ? "grayscale(1) contrast(1.15)" : undefined }} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

export const CanvasFlip: React.FC = () => {
  const { pop, at } = useT();
  const { n } = useFx();
  const turn = (pop(8, 55) - pop(n - 22, 90)) * 180;
  const small = 1 - Math.sin((turn / 180) * Math.PI) * 0.28 - 0.14 * Math.min(at(0, 10), 1 - at(n - 8, n));
  const face: React.CSSProperties = { position: "absolute", inset: 0, backfaceVisibility: "hidden", overflow: "hidden", border: "18px solid #d9cdb4", boxShadow: "0 40px 90px rgba(0,0,0,.6)" };
  return (
    <AbsoluteFill style={{ background: "#17140f", perspective: 2200 }}>
      <AbsoluteFill style={{ transformStyle: "preserve-3d", transform: `scale(${small}) rotateY(${turn}deg)` }}>
        <div style={face}><Shot /></div>
        <div style={{ ...face, transform: "rotateY(180deg)" }}><Photo i={0} /></div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
