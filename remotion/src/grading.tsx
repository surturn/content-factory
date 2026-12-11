// Colour: the look's LUT and temperature, and the mood moments that fade over them.
// With no LUT, temperature or mood in a video, it renders exactly as it did without this file.
import React, { createContext, useContext, useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, OffthreadVideo, staticFile, type EffectsProp } from "remotion";
import { Video } from "@remotion/media";
import { colorCorrection } from "@remotion/effects/color-correction";
import { lut } from "@remotion/effects/lut";
import type { Look, Mood } from "./types";

export type Grade = { effects: EffectsProp | null; mood: Mood | null; k: number };
export const GradeContext = createContext<Grade>({ effects: null, mood: null, k: 0 });
export const useGrade = () => useContext(GradeContext);

const mix = (from: number, to: number, k: number) => from + (to - from) * k;

// The mood on screen at this second, and how far it has faded in (0 to 1).
export const moodAt = (moods: Mood[], t: number) => {
  const mood = moods.find((m) => t >= m.start && t < m.end) ?? null;
  const k = mood ? Math.max(0, Math.min(1, (t - mood.start) / mood.fade, (mood.end - t) / mood.fade)) : 0;
  return { mood, k };
};

export const useGradeEffects = (look: Look, moods: Mood[], t: number): Grade => {
  const file = look.lut || "";
  const [cube, setCube] = useState<string | null>(null);
  const [handle] = useState(() => (file ? delayRender(`load ${file}`) : null));
  useEffect(() => {
    if (handle === null) return;
    fetch(staticFile(file))
      .then((r) => r.text())
      .then((text) => { setCube(text); continueRender(handle); })
      .catch((e) => cancelRender(e));
  }, [file, handle]);
  const { mood, k } = moodAt(moods, t);
  const temperature = look.temperature ?? 0;
  // The same elements for the whole video, so nothing jumps when a mood begins.
  const graded = Boolean(file || temperature || moods.length);
  const effects = graded ? [
    ...(cube ? [lut({ content: cube })] : []),
    colorCorrection({
      temperature: mix(temperature, mood?.temperature ?? temperature, k),
      exposure: mix(0, mood?.exposure ?? 0, k),
      saturation: mix(1, mood?.saturation ?? 1, k),
      contrast: mix(1, mood?.contrast ?? 1, k),
    }),
  ] : null;
  return { effects, mood, k };
};

// The base footage. @remotion/media's Video takes effects; OffthreadVideo does not.
export const BaseVideo: React.FC<{ src: string; style: React.CSSProperties }> = ({ src, style }) => {
  const { effects } = useGrade();
  return effects
    ? <Video muted src={staticFile(src)} effects={effects} style={style} />
    : <OffthreadVideo muted src={staticFile(src)} style={style} />;
};
