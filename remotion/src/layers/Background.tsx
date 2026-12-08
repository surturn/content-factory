import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, staticFile } from "remotion";
import { grade } from "../grade";
import type { Look } from "../types";

const FILTERS = {
  darken: "blur(14px) brightness(0.34) saturate(0.85) contrast(1.1)",
  soft: "blur(9px) brightness(0.68) saturate(0.95)",
};

// What is behind the speaker. Without a cut-out the footage is always shown as filmed.
export const Background: React.FC<{ src: string; look: Look; cut: boolean }> = ({ src, look, cut }) => {
  const backdrop = cut ? look.backdrop : "original";
  const fill: React.CSSProperties = { width: "100%", height: "100%", objectFit: "cover" };
  if (backdrop === "color") {
    return <AbsoluteFill style={{ background: `radial-gradient(circle at 55% 32%, rgba(255,255,255,0.16), transparent 60%), ${look.color}` }} />;
  }
  if (backdrop === "image") {
    return (
      <AbsoluteFill>
        <Img src={staticFile(look.image)} style={{ ...fill, filter: "blur(3px) brightness(0.7)" }} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill>
      <OffthreadVideo muted src={staticFile(src)} style={{ ...fill, filter: backdrop === "original" ? grade(look.grade) : FILTERS[backdrop] }} />
      {backdrop === "darken" && <AbsoluteFill style={{ background: "radial-gradient(circle at 62% 34%, rgba(255,160,80,0.22), transparent 55%)" }} />}
    </AbsoluteFill>
  );
};
