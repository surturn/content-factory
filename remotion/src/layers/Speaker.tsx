import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import { grade } from "../grade";
import { useGrade } from "../grading";

// One transparent WebP per film frame, numbered from 000001 like ffmpeg writes them.
export const Speaker: React.FC<{ dir: string; level: number }> = ({ dir, level }) => {
  const n = String(useCurrentFrame() + 1).padStart(6, "0");
  const { effects } = useGrade();
  return (
    <AbsoluteFill>
      <Img src={staticFile(`${dir}/${n}.webp`)} {...(effects ? { effects } : {})} style={{ width: "100%", height: "100%", objectFit: "cover", filter: grade(level) }} />
    </AbsoluteFill>
  );
};
