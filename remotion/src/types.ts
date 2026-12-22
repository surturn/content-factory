export type Cue = { start: number; end: number; words: { t: number; text: string; em: boolean }[] };
export type Fx = {
  name: string; start: number; end: number; text?: string; headTop?: number; assets?: string[]; still?: string;
  hand?: { dir: string; frames: number };
  label?: string; tag?: string | null; steps?: [number, string][];   // counter (fx/overlays.py)
};
export type Look = {
  backdrop: "original" | "darken" | "soft" | "dim" | "color" | "image";
  grade: number; vignette: number; drift: number; accent: string; color: string; image: string;
  temperature?: number; lut?: string;
};
export type Box = [number, number, number, number];
export type FootageItem = {
  start: number; end: number; layout: "split" | "overlay" | "background"; look: "grey-dots" | "natural";
  src: string; boxes: { footage: Box; speaker: Box; cropY: number; captionBottom: number };
};
export type Framing = { start: number; zoom: number; punch: number; ax: number; ay: number };
export type Mood = {
  start: number; end: number; name: string; fade: number;
  exposure: number; temperature: number; saturation: number; contrast: number; vignette: number; film: number;
};
export type ShortProps = {
  durationInFrames: number;
  base: string;
  cutDir: string | null;
  matteOk: boolean;
  look: Look;
  framing: Framing[];
  cues: Cue[];
  effects: Fx[];
  footage?: FootageItem[];
  moods?: Mood[];
};
