import React from "react";
import { Composition, registerRoot } from "remotion";
import { Short } from "./Short";
import type { ShortProps } from "./types";

// Placeholder only: every real render passes its own props, look included.
const defaults: ShortProps = {
  durationInFrames: 240, base: "base.mp4", cutDir: null, matteOk: false, cues: [], effects: [], framing: [],
  look: { backdrop: "original", grade: 1, vignette: 0, drift: 0, accent: "#ffd400", color: "#10141f", image: "" },
};

const Root: React.FC = () => (
  <Composition
    id="Short" component={Short} width={1080} height={1920} fps={30}
    durationInFrames={defaults.durationInFrames} defaultProps={defaults}
    calculateMetadata={({ props }) => ({ durationInFrames: props.durationInFrames })}
  />
);

registerRoot(Root);
