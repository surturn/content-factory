// One grade for the speaker, and for the background when it is left as filmed.
// 1.1 gives contrast 1.1, saturate 1.06, brightness 1.1 (the approved studio look).
export const grade = (g: number) =>
  g === 1 ? "none" : `contrast(${g}) saturate(${(1 + (g - 1) * 0.6).toFixed(3)}) brightness(${g})`;
