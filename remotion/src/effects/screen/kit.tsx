// What every full-screen effect reads, and the small helpers they share.
import React, { createContext, useContext } from "react";
import { AbsoluteFill, Freeze, Img, interpolate, random, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export type FxData = {
  picture: React.ReactNode;           // the composed shot: backdrop, speaker, camera
  from: number;                       // first film frame of the effect
  n: number;                          // its length in frames
  text: string;
  assets: string[];
  still?: string;                     // the last frame before a torn page
  hand?: { dir: string; frames: number };
  cutDir: string | null;              // speaker cut-out frames, null without them
};
export const FxContext = createContext<FxData | null>(null);
export const useFx = () => useContext(FxContext) as FxData;

export const clamp = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
export const useT = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = (delay: number, stiffness = 130) => spring({ frame: f - delay, fps, config: { damping: 14, stiffness } });
  const at = (a: number, b: number, from = 0, to = 1) => interpolate(f, [a, b], [from, to], clamp);
  return { f, fps, pop, at };
};

// The video as it is right now (or at `frame`), filling whatever box it is put in.
export const Shot: React.FC<{ style?: React.CSSProperties; frame?: number }> = ({ style, frame }) => {
  const { picture, from } = useFx();
  return (
    <AbsoluteFill style={{ overflow: "hidden", ...style }}>
      <Sequence from={-from} layout="none">
        {frame === undefined ? picture : <Freeze frame={frame}>{picture}</Freeze>}
      </Sequence>
    </AbsoluteFill>
  );
};
export const Photo: React.FC<{ i: number; style?: React.CSSProperties }> = ({ i, style }) => {
  const { assets } = useFx();
  return <Img src={staticFile(assets[i % assets.length])} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top", ...style }} />;
};
export const Vignette: React.FC<{ strength?: number }> = ({ strength = 0.8 }) => (
  <AbsoluteFill style={{ background: `radial-gradient(ellipse 70% 55% at 50% 45%, transparent 45%, rgba(0,0,0,${strength}) 100%)` }} />
);
export const Grain: React.FC<{ opacity?: number }> = ({ opacity = 0.35 }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ opacity, mixBlendMode: "overlay" }}>
      <svg width="100%" height="100%">
        <filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={f % 17} /><feColorMatrix type="saturate" values="0" /></filter>
        <rect width="100%" height="100%" filter="url(#n)" />
      </svg>
    </AbsoluteFill>
  );
};
