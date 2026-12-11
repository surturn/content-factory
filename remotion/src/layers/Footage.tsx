// Stock clips: the three layouts. The boxes come from Python (fx/footage.py), already in pixels.
import React from "react";
import { AbsoluteFill, OffthreadVideo, Sequence, staticFile } from "remotion";
import { grade } from "../grade";
import { BaseVideo, useGrade } from "../grading";
import { Film } from "./Film";
import { Speaker } from "./Speaker";
import type { Box, FootageItem } from "../types";

const at = ([left, top, width, height]: Box): React.CSSProperties =>
  ({ position: "absolute", left, top, width, height, overflow: "hidden" });

const Clip: React.FC<{ item: FootageItem; radius?: number }> = ({ item, radius = 0 }) => {
  const dots = item.look === "grey-dots";
  const { mood, k } = useGrade();
  // The film darkens the clip; this takes some of its colour with it.
  const tone = mood && k > 0 ? ` brightness(${Math.pow(2, mood.exposure * k)}) saturate(${1 + (mood.saturation - 1) * k})` : "";
  return (
    <div style={{ ...at(item.boxes.footage), borderRadius: radius, boxShadow: radius ? "0 18px 60px rgba(0,0,0,0.6)" : "none" }}>
      <OffthreadVideo muted src={staticFile(item.src)}
        style={{ width: "100%", height: "100%", objectFit: "cover", filter: (dots ? "grayscale(1) contrast(1.15) brightness(0.9)" : "") + tone || "none" }} />
      <Film />
      {dots && <AbsoluteFill style={{ backgroundImage: "radial-gradient(rgba(0,0,0,0.45) 1.2px, transparent 1.4px)", backgroundSize: "6px 6px" }} />}
    </div>
  );
};

type Props = {
  item: FootageItem;
  from: number;                 // its first film frame
  shot: React.ReactNode;        // backdrop and speaker, no camera moves
  cutDir: string | null;
  base: string;
  level: number;
};

export const Footage: React.FC<Props> = ({ item, from, shot, cutDir, base, level }) => {
  if (item.layout === "background") return <Clip item={item} radius={28} />;
  // Everything of the speaker runs on film time, not on the time since this moment began.
  const film = (node: React.ReactNode) => <Sequence from={-from}>{node}</Sequence>;
  const slot = item.boxes.speaker;
  return (
    <AbsoluteFill style={{ backgroundColor: "#05070c" }}>
      <Clip item={item} />
      {item.layout === "split" ? (
        <div style={at(slot)}>
          <div style={{ position: "absolute", left: 0, top: -item.boxes.cropY, width: 1080, height: 1920 }}>
            {film(shot)}
          </div>
        </div>
      ) : cutDir ? (
        <div style={at(slot)}>{film(<Speaker dir={cutDir} level={level} />)}</div>
      ) : (
        <div style={{ ...at(slot), borderRadius: 24 }}>
          {film(<BaseVideo src={base} style={{ width: "100%", height: "100%", objectFit: "cover", filter: grade(level) }} />)}
        </div>
      )}
    </AbsoluteFill>
  );
};
