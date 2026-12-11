// A tiny composition that proves @remotion/effects renders on this PC (tests/test_effects_render.py).
import React from "react";
import { AbsoluteFill, Composition, Img, registerRoot, staticFile } from "remotion";
import { Video } from "@remotion/media";
import { colorCorrection } from "@remotion/effects/color-correction";
import { lut } from "@remotion/effects/lut";

const corners = (f: (r: number, g: number, b: number) => number[]) =>
  [0, 1].flatMap((b) => [0, 1].flatMap((g) => [0, 1].map((r) => f(r, g, b).join(" "))));
const INVERT = ["LUT_3D_SIZE 2", ...corners((r, g, b) => [1 - r, 1 - g, 1 - b])].join("\n");

const Proof: React.FC<{ kind: "image" | "video" }> = ({ kind }) => (
  <AbsoluteFill>
    {kind === "image" ? (
      <Img src={staticFile("grey.png")} effects={[colorCorrection({ exposure: -1 })]} />
    ) : (
      <Video muted src={staticFile("red.mp4")} effects={[lut({ content: INVERT })]} />
    )}
  </AbsoluteFill>
);

registerRoot(() => (
  <Composition id="Proof" component={Proof} width={320} height={320} fps={30} durationInFrames={30}
    defaultProps={{ kind: "image" as const }} />
));
