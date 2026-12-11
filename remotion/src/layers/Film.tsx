// The dark film of a mood. It sits on the room and on stock clips, never on text.
import React from "react";
import { AbsoluteFill } from "remotion";
import { useGrade } from "../grading";

// Without a cut-out the film lands on the face too, so it is much weaker there.
export const Film: React.FC<{ strength?: number }> = ({ strength = 1 }) => {
  const { mood, k } = useGrade();
  return mood && k > 0 ? <AbsoluteFill style={{ backgroundColor: `rgba(8,14,28,${mood.film * k * strength})` }} /> : null;
};
