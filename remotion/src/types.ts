export type Cue = { start: number; end: number; words: { t: number; text: string; em: boolean }[] };
export type Fx = { name: string; start: number; end: number; text?: string; headTop?: number; assets?: string[]; still?: string; hand?: { dir: string; frames: number } };
export type Look = {
  backdrop: "original" | "darken" | "soft" | "color" | "image";
  grade: number; vignette: number; drift: number; accent: string; color: string; image: string;
};
export type Framing = { start: number; zoom: number; punch: number; ax: number; ay: number };
export type ShortProps = {
  durationInFrames: number;
  base: string;
  cutDir: string | null;
  matteOk: boolean;
  look: Look;
  framing: Framing[];
  cues: Cue[];
  effects: Fx[];
};
