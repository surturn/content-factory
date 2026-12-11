// The film look: a LUT and a temperature shift on the base video and the cut-out speaker.
// With nothing to grade, both render exactly as they did without this file.
import React, { createContext, useContext, useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, OffthreadVideo, staticFile, type EffectsProp } from "remotion";
import { Video } from "@remotion/media";
import { colorCorrection } from "@remotion/effects/color-correction";
import { lut } from "@remotion/effects/lut";
import type { Look } from "./types";

export const GradeContext = createContext<EffectsProp | null>(null);
export const useGrade = () => useContext(GradeContext);

// The effects for one frame, or null when there is nothing to apply.
export const useGradeEffects = (look: Look): EffectsProp | null => {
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
  const temperature = look.temperature ?? 0;
  const effects = [
    ...(cube ? [lut({ content: cube })] : []),
    ...(temperature ? [colorCorrection({ temperature })] : []),
  ];
  return effects.length ? effects : null;
};

// The base footage. @remotion/media's Video takes effects; OffthreadVideo does not.
export const BaseVideo: React.FC<{ src: string; style: React.CSSProperties }> = ({ src, style }) => {
  const effects = useGrade();
  return effects
    ? <Video muted src={staticFile(src)} effects={effects} style={style} />
    : <OffthreadVideo muted src={staticFile(src)} style={style} />;
};
