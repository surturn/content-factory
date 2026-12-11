// The dark film of a mood. It sits on the room and on stock clips, never on text.
import React from "react";
import { AbsoluteFill } from "remotion";
import { useGrade } from "../grading";

export const Film: React.FC = () => {
  const { mood, k } = useGrade();
  return mood && k > 0 ? <AbsoluteFill style={{ backgroundColor: `rgba(8,14,28,${mood.film * k})` }} /> : null;
};
