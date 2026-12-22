import React from "react";
import { AbsoluteFill, interpolate, Sequence, useCurrentFrame, useVideoConfig } from "remotion";
import { Background } from "./layers/Background";
import { Speaker } from "./layers/Speaker";
import { Captions } from "./layers/Captions";
import { Footage } from "./layers/Footage";
import { GradeContext, useGradeEffects } from "./grading";
import { TextBehind } from "./effects/TextBehind";
import { FloatingCard } from "./effects/FloatingCard";
import { Counter } from "./effects/Counter";
import { CaptionArrow } from "./effects/CaptionArrow";
import { Interjection } from "./effects/Interjection";
import { Verdict } from "./effects/Verdict";
import { IconStrip } from "./effects/IconStrip";
import { zoomThrough } from "./effects/ZoomThrough";
import { FxContext, SCREEN } from "./effects/screen";
import { focusFilter } from "./focus";
import type { Fx, ShortProps } from "./types";

const HELD_ZOOM_MAX = 1.15;
const PUNCH_SECONDS = 0.18;

const timed = (fx: Fx, fps: number, key: number, node: (frames: number) => React.ReactNode) => {
  const from = Math.round(fx.start * fps);
  const frames = Math.max(1, Math.round(fx.end * fps) - from);
  return <Sequence key={key} from={from} durationInFrames={frames}>{node(frames)}</Sequence>;
};

export const Short: React.FC<ShortProps> = (p) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const graded = useGradeEffects(p.look, p.moods ?? [], t);
  const vignette = p.look.vignette + ((graded.mood?.vignette ?? p.look.vignette) - p.look.vignette) * graded.k;

  // Camera: slow drift, plus the punch-in framing of the current cut, anchored on the face.
  const drift = interpolate(frame, [0, Math.max(1, p.durationInFrames - 1)], [1, 1 + p.look.drift]);
  const shot = [...p.framing].reverse().find((s) => t >= s.start - 1e-3);
  const punch = shot ? 1 + (shot.punch - 1) * Math.max(0, 1 - (t - shot.start) / PUNCH_SECONDS) : 1;
  const scale = Math.min(HELD_ZOOM_MAX, drift * (shot?.zoom ?? 1) * punch) * zoomThrough(frame, fps, p.effects);
  // In percent, so the same camera works when an effect shows the shot in a smaller box.
  const origin = shot ? `${(shot.ax / 1080) * 100}% ${(shot.ay / 1920) * 100}%` : "50% 38%";

  const cut = p.matteOk && p.cutDir !== null;
  const text = p.effects.filter((e) => e.name === "text-behind").map((e, i) =>
    timed(e, fps, i, (n) => <TextBehind text={e.text ?? ""} frames={n} inFront={!cut} headTop={e.headTop ?? 0.24} accent={e.accent ?? p.look.accent} />));
  const picture = (
    <AbsoluteFill style={{ transform: `scale(${scale})`, transformOrigin: origin }}>
      <Background src={p.base} look={p.look} cut={cut} />
      {cut && <Speaker dir={p.cutDir as string} level={p.look.grade} />}
    </AbsoluteFill>
  );
  const footage = p.footage ?? [];
  const showing = footage.find((f) => t >= f.start - 1e-3 && t < f.end - 1e-3);
  const still = (
    <AbsoluteFill>
      <Background src={p.base} look={p.look} cut={cut} />
      {cut && <Speaker dir={p.cutDir as string} level={p.look.grade} />}
    </AbsoluteFill>
  );
  return (
    <GradeContext.Provider value={graded}>
    <AbsoluteFill style={{ backgroundColor: "#05070c" }}>
      <AbsoluteFill style={{ transform: `scale(${scale})`, transformOrigin: origin, filter: focusFilter(p.focus, t) }}>
        <Background src={p.base} look={p.look} cut={cut} />
        {cut && text}
        {cut && <Speaker dir={p.cutDir as string} level={p.look.grade} />}
      </AbsoluteFill>
      <AbsoluteFill style={{ opacity: vignette }}>
        <AbsoluteFill style={{ background: "radial-gradient(ellipse 75% 60% at 50% 40%, transparent 55%, rgba(0,0,0,0.62) 100%)" }} />
        <AbsoluteFill style={{ background: "linear-gradient(100deg, rgba(0,0,0,0.38) 0%, transparent 45%, rgba(255,170,90,0.07) 100%)" }} />
      </AbsoluteFill>
      {!cut && text}
      {p.effects.filter((e) => e.name in SCREEN).map((e, i) => timed(e, fps, i, (n) => {
        const Effect = SCREEN[e.name];
        return (
          <FxContext.Provider value={{
            picture, n, from: Math.round(e.start * fps), text: e.text ?? "", assets: e.assets ?? [],
            still: e.still, hand: e.hand, cutDir: cut ? p.cutDir : null,
          }}>
            {/* isolate: nothing inside an effect may rise above the captions */}
            <AbsoluteFill style={{ isolation: "isolate" }}><Effect /></AbsoluteFill>
          </FxContext.Provider>
        );
      }))}
      {p.effects.filter((e) => e.name === "floating-card").map((e, i) =>
        timed(e, fps, i, (n) => <FloatingCard text={e.text ?? ""} frames={n} accent={e.accent ?? p.look.accent} />))}
      {p.effects.filter((e) => e.name === "counter").map((e, i) =>
        timed(e, fps, i, (n) => <Counter steps={e.steps ?? []} label={e.label} start={e.start} frames={n} accent={e.accent ?? p.look.accent} />))}
      {p.effects.filter((e) => e.name === "interjection").map((e, i) =>
        timed(e, fps, i, (n) => <Interjection text={e.text ?? ""} frames={n} accent={e.accent} />))}
      {p.effects.filter((e) => e.name === "verdict").map((e, i) =>
        timed(e, fps, i, (n) => <Verdict verdict={e.verdict ?? ""} colour={e.colour ?? "#FFB020"} note={e.note} frames={n} />))}
      {p.effects.filter((e) => e.name === "caption-arrow").map((e, i) =>
        timed(e, fps, i, () => <CaptionArrow text={e.text ?? ""} curve={e.curve ?? []} head={e.head ?? []}
          textBox={e.text_box ?? [90, 1101, 990, 1202]} size={e.size ?? 84} draw={e.draw ?? 0.5}
          accent={e.accent ?? p.look.accent} />))}
      {footage.map((f, i) => {
        const from = Math.round(f.start * fps);
        return (
          <Sequence key={i} from={from} durationInFrames={Math.max(1, Math.round(f.end * fps) - from)}>
            <Footage item={f} from={from} shot={still} cutDir={cut ? p.cutDir : null} base={p.base} level={p.look.grade} />
          </Sequence>
        );
      })}
      <IconStrip strip={p.strip} loop={p.loop} />
      <Captions cues={p.cues} accent={p.look.accent} bottomAt={showing?.boxes.captionBottom} until={p.captionsUntil ?? undefined} />
    </AbsoluteFill>
    </GradeContext.Provider>
  );
};
