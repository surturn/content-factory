// A ghost hand rises holding the shot and throws it at the viewer.
// The hand is a Google Flow clip on black (fx-assets/phantom-hand.mp4, split into frames).
import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile } from "remotion";
import { Shot, clamp, useFx, useT } from "./kit";

const SOURCE_FPS = 24;
// Film frame to second of the hand clip: quick rise, short hold, grab, lunge out.
const CLIP: [number[], number[]] = [[0, 18, 30, 42, 54], [0, 3.2, 5.4, 7.0, 8.4]];
// Where the palm is in the hand clip (fraction of height) at each second of it.
const PALM: [number[], number[]] = [[0, 0.4, 0.8, 1.25, 1.7, 2.5, 3.2], [1.15, 0.9, 0.75, 0.65, 0.57, 0.45, 0.4]];

export const PhantomHand: React.FC = () => {
  const { f, at, pop } = useT();
  const { hand } = useFx();
  const second = interpolate(f, CLIP[0], CLIP[1], clamp);
  const palm = interpolate(second, PALM[0], PALM[1], clamp) * 1920;
  const wind = at(22, 32);
  const thrown = pop(32, 85);
  const w = 400 + thrown * 680;
  const h = w * (16 / 9);
  const heldTop = palm - 600 + wind * 90;
  const frame = String(Math.min(hand!.frames, Math.floor(second * SOURCE_FPS) + 1)).padStart(6, "0");
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 50%, #16203a, #03040a)", perspective: 1600 }}>
      {/* Black becomes clear; the blue of the hand sets how solid it is. */}
      <svg width="0" height="0">
        <filter id="ghost" colorInterpolationFilters="sRGB">
          <feColorMatrix type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 2.4 0 -0.04" />
        </filter>
      </svg>
      <div style={{
        position: "absolute", left: 540 - w / 2 - (1 - thrown) * 20, top: (1 - thrown) * heldTop, width: w, height: h,
        overflow: "hidden", borderRadius: 34 * (1 - thrown), zIndex: thrown > 0.35 ? 2 : 0,
        boxShadow: "0 30px 110px rgba(110,165,255,.55)",
        transform: `rotateX(${(1 - thrown) * wind * 24 - Math.sin(thrown * Math.PI) * 20}deg) rotate(${(1 - thrown) * -5}deg)`,
      }}>
        <Shot />
      </div>
      {f < 54 && (
        <Img src={staticFile(`${hand!.dir}/${frame}.jpg`)} style={{ position: "absolute", width: "100%", height: "100%", filter: "url(#ghost)", zIndex: 1 }} />
      )}
    </AbsoluteFill>
  );
};
