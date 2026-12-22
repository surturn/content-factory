// A tiny composition that proves @remotion/effects renders on this PC (tests/test_effects_render.py).
import React from "react";
import { AbsoluteFill, Composition, Img, registerRoot, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Video } from "@remotion/media";
import { colorCorrection } from "@remotion/effects/color-correction";
import { lut } from "@remotion/effects/lut";
import { Counter } from "../src/effects/Counter";
import { CaptionArrow } from "../src/effects/CaptionArrow";
import { Interjection } from "../src/effects/Interjection";
import { Verdict } from "../src/effects/Verdict";
import { IconStrip } from "../src/effects/IconStrip";
import { focusFilter } from "../src/focus";
import type { Focus, Fx, LoopEv, StripEv } from "../src/types";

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

// Overlay effects (fx/overlays.py events) on plain grey, for tests/test_overlay_render.py.
const ACCENT = "#ffd400";
const Overlay: React.FC<{ effects: Fx[]; focus?: Focus | null; strip?: StripEv | null; loop?: LoopEv | null }> = ({ effects, focus, strip, loop }) => {
  const frame = useCurrentFrame();
  return (
  <AbsoluteFill>
    <AbsoluteFill style={{ backgroundColor: "#808080", filter: focusFilter(focus, frame / 30) }} />
    {effects.map((e, i) => {
      const from = Math.round(e.start * 30);
      const frames = Math.max(1, Math.round(e.end * 30) - from);
      return (
        <Sequence key={i} from={from} durationInFrames={frames}>
          {e.name === "caption-arrow" && <CaptionArrow text={e.text ?? ""} curve={e.curve ?? []} head={e.head ?? []}
            textBox={e.text_box ?? [90, 1101, 990, 1202]} size={e.size ?? 84} draw={e.draw ?? 0.5} accent={e.accent ?? ACCENT} />}
          {e.name === "interjection" && <Interjection text={e.text ?? ""} frames={frames} accent={e.accent} />}
          {e.name === "verdict" && <Verdict verdict={e.verdict ?? ""} colour={e.colour ?? "#FFB020"} note={e.note} frames={frames} />}
          {e.name === "counter" && <Counter steps={e.steps ?? []} label={e.label} start={e.start} frames={frames} accent={e.accent ?? ACCENT} />}
        </Sequence>
      );
    })}
    <IconStrip strip={strip} loop={loop} />
  </AbsoluteFill>
  );
};

registerRoot(() => (
  <>
    <Composition id="Proof" component={Proof} width={320} height={320} fps={30} durationInFrames={30}
      defaultProps={{ kind: "image" as const }} />
    <Composition id="Overlay" component={Overlay} width={1080} height={1920} fps={30} durationInFrames={90}
      defaultProps={{ effects: [] as Fx[], focus: null as Focus | null, strip: null as StripEv | null, loop: null as LoopEv | null }} />
  </>
));
