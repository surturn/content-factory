import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { grade } from "../grade";
import { BaseVideo, useGrade } from "../grading";
import type { Look } from "../types";
import { Film } from "./Film";

const FILTERS = {
  darken: "blur(14px) brightness(0.34) saturate(0.85) contrast(1.1)",
  soft: "blur(9px) brightness(0.68) saturate(0.95)",
  dim: "blur(4px) brightness(0.6) saturate(0.95)",
};

// What is behind the speaker. Without a cut-out the footage is always shown as filmed.
const Backdrop: React.FC<{ src: string; look: Look; cut: boolean }> = ({ src, look, cut }) => {
  const backdrop = cut ? look.backdrop : "original";
  const amber = 1 - useGrade().k;   // the warm tint leaves as a mood arrives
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
      <BaseVideo src={src} style={{ ...fill, filter: backdrop === "original" ? grade(look.grade) : FILTERS[backdrop] }} />
      {backdrop === "dim" && <AbsoluteFill style={{ background: "#ffbe86", mixBlendMode: "multiply", opacity: amber }} />}
      {backdrop === "dim" && <AbsoluteFill style={{ background: "radial-gradient(circle at 68% 30%, rgba(255,150,60,0.30), transparent 60%)", opacity: amber }} />}
      {backdrop === "darken" && <AbsoluteFill style={{ background: "radial-gradient(circle at 62% 34%, rgba(255,160,80,0.22), transparent 55%)" }} />}
    </AbsoluteFill>
  );
};

export const Background: React.FC<{ src: string; look: Look; cut: boolean }> = (props) => (
  <>
    <Backdrop {...props} />
    <Film strength={props.cut ? 1 : 0.35} />
  </>
);
