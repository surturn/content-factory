import React from "react";
import { Collage, PhoneShowcase, PhotoWall, Room, ScrollUp } from "./scenes";
import { CanvasFlip, GloomyRewind, OldTv, OpeningArc, SizeVariety } from "./shots";
import { RetroPrint } from "./retro";
import { TearUpPaper } from "./tear";
import { PhantomHand } from "./hand";
import { PaperScraps, TearAway } from "./paper";

export { FxContext } from "./kit";

// Keys are the effect names used in edit plans (fx/effects.py).
export const SCREEN: Record<string, React.FC> = {
  "photo-wall": PhotoWall, "scroll-up": ScrollUp, collage: Collage, "phone-showcase": PhoneShowcase,
  room: Room, "opening-arc": OpeningArc, "old-tv": OldTv, "size-variety": SizeVariety,
  "phantom-hand": PhantomHand, "gloomy-rewind": GloomyRewind, "retro-print": RetroPrint,
  "tear-away": TearAway, "tear-paper": TearUpPaper, "canvas-flip": CanvasFlip, "paper-scraps": PaperScraps,
};
