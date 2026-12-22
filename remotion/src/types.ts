export type Cue = { start: number; end: number; words: { t: number; text: string; em: boolean; color?: string }[] };   // color: a tagged word (#18)
export type Fx = {
  name: string; start: number; end: number; text?: string; headTop?: number; assets?: string[]; still?: string;
  hand?: { dir: string; frames: number };
  label?: string; tag?: string | null; steps?: [number, string][];   // counter (fx/overlays.py)
  accent?: string;   // a tagged effect's palette colour (#18)
  // caption-arrow (#21): geometry from fx/overlays.py arrow_path, in frame pixels
  curve?: [number, number][]; head?: [number, number][]; text_box?: [number, number, number, number];
  draw?: number; size?: number; text_y?: number;
  verdict?: string; colour?: string; note?: string;   // verdict stamp (#23)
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
// Dim and blur the picture behind a card (#20): keys are [t, amount 0..1] from fx/overlays.py.
export type Focus = { keys: [number, number][]; blur: number; dim: number };
// Icon strip and open-loop ring (#16), built by fx/overlays.py strip_event and loop_event.
export type StripEv = { start: number; end: number; items: { t: number; icon: string; label: string }[]; svgs: Record<string, string> };
export type LoopEv = { start: number; end: number; timeline: { t: number; state: string }[] };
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
  focus?: Focus | null;
  captionsUntil?: number | null;
  strip?: StripEv | null;
  loop?: LoopEv | null;   // captions stop where the caption-arrow starts (#21)
};
