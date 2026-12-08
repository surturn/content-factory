// Retro print: graffiti words printed on the wall behind the speaker.
import React from "react";
import { AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame } from "remotion";
import { loadFont as spray } from "@remotion/google-fonts/RubikSprayPaint";
import { loadFont as marker } from "@remotion/google-fonts/PermanentMarker";
import { loadFont as tag } from "@remotion/google-fonts/SedgwickAveDisplay";
import { fitText } from "@remotion/layout-utils";
import { Grain, Shot, useFx, useT } from "./kit";

const SPRAY = spray("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily;
const MARKER = marker("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily;
const TAG = tag("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily;

const INK = { red: "#c8372d", blue: "#1f3a93", black: "#1b1a18", mustard: "#d99a1e", teal: "#1d7a74" };

// x, y, size, turn, font, ink. The plan's lines fill these places in turn.
const PLACES: [number, number, number, number, string, string][] = [
  [-30, 40, 300, -7, SPRAY, INK.red],
  [420, 330, 150, 5, MARKER, INK.black],
  [60, 470, 280, -3, TAG, INK.blue],
  [-20, 800, 225, 6, SPRAY, INK.mustard],
  [560, 1040, 130, -11, MARKER, INK.teal],
  [30, 1180, 230, -5, SPRAY, INK.blue],
  [250, 1420, 250, 4, TAG, INK.red],
  [20, 1700, 150, -2, MARKER, INK.black],
];

const Cut: React.FC<{ dir: string }> = ({ dir }) => {
  const n = String(useCurrentFrame() + 1).padStart(6, "0");
  return <Img src={staticFile(`${dir}/${n}.webp`)} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: "sepia(.22) contrast(1.08) saturate(1.05) drop-shadow(12px 0 0 #f7f0dd) drop-shadow(-12px 0 0 #f7f0dd) drop-shadow(0 -12px 0 #f7f0dd) drop-shadow(0 24px 34px rgba(0,0,0,.35))" }} />;
};

export const RetroPrint: React.FC = () => {
  const { pop, at } = useT();
  const { text, cutDir, from, n } = useFx();
  const lines = text.split(/\n|\|/).map((l) => l.trim()).filter(Boolean);
  return (
    <AbsoluteFill style={{ background: "#eadfc2", overflow: "hidden" }}>
      {/* Without a cut-out the words are printed over the footage instead. */}
      {!cutDir && <Shot style={{ filter: "sepia(.35) contrast(1.05)" }} />}
      <AbsoluteFill style={{ backgroundImage: "radial-gradient(rgba(80,60,30,.28) 22%, transparent 24%)", backgroundSize: "15px 15px" }} />
      <AbsoluteFill style={{ transform: `scale(${at(0, n, 1.06, 1)})` }}>
        {PLACES.map(([x, y, size, turn, font, ink], i) => {
          const word = lines[i % lines.length];
          const k = pop(i * 3, 220);
          // Long lines shrink so they stay on the page.
          const fit = Math.min(size, fitText({ text: word, withinWidth: 1020 - Math.max(0, x), fontFamily: font, fontWeight: "400" }).fontSize);
          return (
            <div key={i} style={{ position: "absolute", left: x, top: y, whiteSpace: "nowrap", fontFamily: font, fontSize: fit, lineHeight: 1, color: ink, mixBlendMode: "multiply", opacity: Math.min(1, k) * 0.92, transform: `rotate(${turn}deg) scale(${1.5 - k * 0.5})`, textShadow: `7px 6px 0 rgba(200,55,45,.28)` }}>
              {word}
            </div>
          );
        })}
      </AbsoluteFill>
      {cutDir && <Sequence from={-from} layout="none"><Cut dir={cutDir} /></Sequence>}
      <Grain opacity={0.45} />
    </AbsoluteFill>
  );
};
