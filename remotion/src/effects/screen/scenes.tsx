// Showcase scenes built from the plan's pictures; they cover the speaker.
import React from "react";
import { AbsoluteFill, Img, random, staticFile } from "remotion";
import { Photo, Vignette, useFx, useT } from "./kit";

const card: React.CSSProperties = { overflow: "hidden", borderRadius: 18, boxShadow: "0 30px 60px rgba(0,0,0,.55)", flexShrink: 0 };

export const PhotoWall: React.FC = () => {
  const { at } = useT();
  const { n } = useFx();
  return (
    <AbsoluteFill style={{ background: "#07080d", perspective: 1500 }}>
      <AbsoluteFill style={{ transformStyle: "preserve-3d", transform: `translateZ(${at(0, n, -250, 120)}px) rotateY(${at(0, n, -34, -14)}deg) rotateX(7deg)` }}>
        {Array.from({ length: 20 }, (_, i) => (
          <div key={i} style={{ ...card, position: "absolute", width: 370, height: 480, left: -270 + (i % 4) * 400, top: -170 + Math.floor(i / 4) * 510 + (i % 2) * 90 }}>
            <Photo i={i} />
          </div>
        ))}
      </AbsoluteFill>
      <Vignette />
    </AbsoluteFill>
  );
};

export const ScrollUp: React.FC = () => {
  const { f } = useT();
  const { n } = useFx();
  const rows = Math.ceil((n * 17 + 2600) / 574);
  return (
    <AbsoluteFill style={{ background: "#0b0d14", perspective: 1300, overflow: "hidden" }}>
      <div style={{ position: "absolute", left: -350, top: -300, width: 1780, display: "flex", gap: 34, transform: "rotateX(34deg) rotateZ(-9deg) scale(1.08)" }}>
        {[0, 1, 2, 3].map((col) => (
          <div key={col} style={{ width: 420, display: "flex", flexDirection: "column", gap: 34, transform: `translateY(${300 - f * (9 + (col % 3) * 4)}px)` }}>
            {Array.from({ length: rows }, (_, i) => <div key={i} style={{ ...card, height: 540 }}><Photo i={i + col * 3} /></div>)}
          </div>
        ))}
      </div>
      <Vignette />
    </AbsoluteFill>
  );
};

export const Collage: React.FC = () => {
  const { pop, at } = useT();
  const { n } = useFx();
  const spots = [[30, 90, 520, -7], [520, 200, 520, 6], [130, 640, 480, 4], [560, 800, 470, -5], [20, 1120, 500, -3], [500, 1260, 540, 8], [270, 420, 560, -2]];
  return (
    <AbsoluteFill style={{ background: "#c5322c" }}>
      <AbsoluteFill style={{ transform: `scale(${at(0, n, 1.08, 1)})` }}>
        {spots.map(([x, y, w, r], i) => {
          const k = pop(i * 7, 190);
          return (
            <div key={i} style={{ position: "absolute", left: x, top: y, width: w, height: w * 1.2, padding: 20, background: "#f6f2e8", boxShadow: "0 26px 50px rgba(0,0,0,.4)", transform: `scale(${2 - k}) rotate(${r * k + (random(`c${i}`) - 0.5) * 3}deg)`, opacity: Math.min(1, k * 2) }}>
              <Photo i={i} />
              <div style={{ position: "absolute", top: -22, left: w / 2 - 90, width: 180, height: 46, background: "rgba(255,230,150,.75)", transform: "rotate(-4deg)" }} />
            </div>
          );
        })}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const PhoneShowcase: React.FC = () => {
  const { f, pop, at } = useT();
  const { n } = useFx();
  const k = pop(0, 80);
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 35%, #3a2f7a, #090814 70%)", perspective: 2000, alignItems: "center", justifyContent: "center" }}>
      <div style={{ width: 640, height: 1320, borderRadius: 96, padding: 22, background: "linear-gradient(150deg,#d7d9e0,#4a4d57 35%,#23252c)", boxShadow: "60px 90px 120px rgba(0,0,0,.65)", transform: `translateY(${(1 - k) * 1300}px) rotateY(${at(0, n, -32, 24)}deg) rotateX(${at(0, n, 10, 3)}deg) rotate(-3deg)` }}>
        <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: 76, overflow: "hidden", background: "#000" }}>
          <Photo i={Math.floor(f / 30)} style={{ objectPosition: `50% ${(f % 30) * 3}%` }} />
          <div style={{ position: "absolute", top: 24, left: 200, width: 196, height: 52, borderRadius: 30, background: "#000" }} />
          <AbsoluteFill style={{ background: "linear-gradient(115deg, rgba(255,255,255,.22), transparent 38%)" }} />
        </div>
      </div>
    </AbsoluteFill>
  );
};

// A pitch dark room: only the 16:9 pictures show where the walls are.
export const Room: React.FC = () => {
  const { at } = useT();
  const { n, assets } = useFx();
  const D = 1300;
  const wall: React.CSSProperties = { position: "absolute", top: 0, height: 1920, display: "flex", flexDirection: "column", gap: 70, alignItems: "center", justifyContent: "center", backfaceVisibility: "hidden" };
  const hang = (first: number, width: number) => [0, 1, 2].map((row) => (
    <Img key={row} src={staticFile(assets[(first + row) % assets.length])} style={{ width, height: (width * 9) / 16, objectFit: "cover", flexShrink: 0 }} />
  ));
  return (
    <AbsoluteFill style={{ background: "#000", perspective: 1100, perspectiveOrigin: "50% 50%" }}>
      <AbsoluteFill style={{ transformStyle: "preserve-3d", transform: `translateZ(${at(0, n, -250, 280)}px) rotateY(${at(0, n, -16, 16)}deg)` }}>
        <div style={{ ...wall, left: 0, width: 1080, transform: `translateZ(${-D}px)` }}>{hang(0, 960)}</div>
        <div style={{ ...wall, left: -D / 2 - 60, width: D, transform: `translateZ(${-D / 2}px) rotateY(90deg)` }}>{hang(3, 1000)}</div>
        <div style={{ ...wall, left: 1140 - D / 2, width: D, transform: `translateZ(${-D / 2}px) rotateY(-90deg)` }}>{hang(5, 1000)}</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
