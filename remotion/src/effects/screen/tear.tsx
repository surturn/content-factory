// A page torn out in one move, no hand shown: the sheet pinches, curls inward,
// splits from the pinch and peels away over the incoming shot.
import React, { useEffect, useRef, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, interpolate, random, staticFile } from "remotion";
import { Shot, clamp, useFx, useT } from "./kit";

const W = 1080, H = 1920, COLS = 48, ROWS = 160;
const PINCH_V = 0.42;

// The torn line: a slight diagonal with large bends and fine fibres.
const tearAt = (v: number) => {
  const i = Math.round(v * ROWS);
  const bend = Math.sin(v * 9.5) * 0.028 + Math.sin(v * 23 + 1.3) * 0.012;
  return 0.54 - (v - PINCH_V) * 0.1 + bend + (random(`rip${i}`) - 0.5) * 0.016;
};

const VERT = `
attribute vec2 uv; attribute float edge;
uniform float side, pinch, split, shadow;
varying vec2 vUv; varying float vD, vTheta, vCrease;
const float PI = 3.14159265;
const float ASPECT = 1.7777778;
void main() {
  vec2 p = vec2(uv.x, uv.y * ASPECT);
  vec2 grab = vec2(0.54, ${PINCH_V} * ASPECT);
  float z = 0.0;

  // Pinch: the sheet is drawn in toward one point and lifts there.
  vec2 to = grab - p;
  float near = exp(-dot(to, to) * 5.0);
  float held = pinch * (1.0 - smoothstep(0.0, 0.45, split));
  p += to * held * (0.10 + 0.42 * near);
  z += held * near * 0.22;
  float a = atan(to.y, to.x);
  vCrease = held * (sin(a * 5.0 + length(to) * 9.0) * 0.6 + sin(a * 13.0 + 2.0) * 0.4) * exp(-length(to) * 4.0) * 0.55;
  // The sides cup inward as the page is gripped.
  float far = uv.x - 0.54;
  p.x -= far * abs(far) * held * 0.30;
  z += far * far * held * 0.55;

  // Split: the rip starts at the pinch and runs up and down the page.
  float reach = abs(uv.y - ${PINCH_V}) * 0.75;
  float k = clamp((split - reach * 0.55) / (1.0 - reach * 0.55), 0.0, 1.0);

  // Curl: the torn edge rolls back over a cylinder that travels outward.
  float d = edge;
  float len = k * 0.85;
  float radius = 0.034 + 0.03 * k;
  float s = len - d;
  vTheta = 0.0;
  if (s > 0.0) {
    float theta = s / radius;
    vTheta = min(theta, PI);
    float rolled = theta < PI ? radius * sin(theta) : -(s - PI * radius);
    p.x += side * (s - rolled);
    z += radius * (1.0 - cos(vTheta));
  }
  p.x += side * (pow(k, 3.2) * 1.15 + smoothstep(0.0, 0.15, k) * 0.012);
  p.y += pow(k, 2.0) * (0.12 + side * 0.04);

  vUv = uv; vD = d;
  vec2 c = vec2(p.x, p.y / ASPECT);
  c = (c - 0.5) / (1.0 - z * 0.55) + 0.5;
  if (shadow > 0.5) c += vec2(0.035, 0.022) * (0.4 + z * 3.0);
  gl_Position = vec4(c.x * 2.0 - 1.0, 1.0 - c.y * 2.0, -z, 1.0);
}`;

const FRAG = `
precision highp float;
uniform sampler2D tex; uniform float shadow, split, pinch, side;
varying vec2 vUv; varying float vD, vTheta, vCrease;
float noise(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  if (shadow > 0.5) { gl_FragColor = vec4(0.0, 0.0, 0.0, 0.2); return; }
  vec3 col = texture2D(tex, vUv).rgb;
  float torn = smoothstep(0.0, 0.04, split);
  float rim = 0.006 + 0.012 * noise(floor(vUv * vec2(220.0, 520.0)));
  if (vD < rim * torn) col = vec3(0.98, 0.96, 0.91);
  col *= 1.0 + vCrease * 0.35;
  float light = 1.0 - 0.38 * sin(vTheta);
  if (vTheta > 1.5708) {
    vec3 back = vec3(0.93, 0.90, 0.83) + (noise(vUv * 900.0) - 0.5) * 0.05;
    col = mix(back, col, 0.09);
    light = 0.80 + 0.20 * (vTheta - 1.5708) / 1.5708;
  }
  gl_FragColor = vec4(col * light, 1.0);
}`;

// One half of the page: columns run from the outer edge to the torn line.
const half = (side: -1 | 1) => {
  const data: number[] = [];
  const point = (i: number, j: number) => {
    const v = j / ROWS, t = i / COLS, rip = tearAt(v);
    const near = 1 - (1 - t) * (1 - t);   // finer columns beside the rip
    const u = side < 0 ? rip * near : 1 - (1 - rip) * near;
    data.push(u, v, Math.abs(rip - u));
  };
  for (let j = 0; j < ROWS; j++)
    for (let i = 0; i < COLS; i++)
      for (const [a, b] of [[i, j], [i + 1, j], [i, j + 1], [i + 1, j], [i + 1, j + 1], [i, j + 1]]) point(a, b);
  return new Float32Array(data);
};

const setup = (canvas: HTMLCanvasElement) => {
  const gl = canvas.getContext("webgl", { premultipliedAlpha: false, preserveDrawingBuffer: true })!;
  const prog = gl.createProgram()!;
  for (const [type, src] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]] as const) {
    const s = gl.createShader(type)!;
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? "shader");
    gl.attachShader(prog, s);
  }
  gl.linkProgram(prog);
  gl.useProgram(prog);
  const halves = ([-1, 1] as const).map((side) => {
    const buf = gl.createBuffer()!;
    const data = half(side);
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    return { side, buf, count: data.length / 3 };
  });
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]])
    gl.texParameteri(gl.TEXTURE_2D, k, v);
  return { gl, prog, halves };
};

const Page: React.FC<{ src: string; pinch: number; split: number }> = ({ src, pinch, split }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const ctx = useRef<ReturnType<typeof setup> | null>(null);
  const [handle] = useState(() => delayRender("page"));
  useEffect(() => {
    const wait = delayRender(`page ${src}`);
    const img = new Image();
    img.onload = () => {
      ctx.current ??= setup(ref.current!);
      const { gl, prog, halves } = ctx.current;
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
      gl.viewport(0, 0, W, H);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      const u = (name: string, value: number) => gl.uniform1f(gl.getUniformLocation(prog, name), value);
      u("pinch", pinch);
      u("split", split);
      for (const shadow of [1, 0]) {
        if (shadow) { gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); }
        else { gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); }
        u("shadow", shadow);
        for (const h of halves) {
          gl.bindBuffer(gl.ARRAY_BUFFER, h.buf);
          const uv = gl.getAttribLocation(prog, "uv"), edge = gl.getAttribLocation(prog, "edge");
          gl.enableVertexAttribArray(uv);
          gl.vertexAttribPointer(uv, 2, gl.FLOAT, false, 12, 0);
          gl.enableVertexAttribArray(edge);
          gl.vertexAttribPointer(edge, 1, gl.FLOAT, false, 12, 8);
          u("side", h.side);
          gl.drawArrays(gl.TRIANGLES, 0, h.count);
        }
      }
      continueRender(wait);
      continueRender(handle);
    };
    img.src = src;
  }, [src, pinch, split, handle]);
  return <canvas ref={ref} width={W} height={H} style={{ position: "absolute", inset: 0 }} />;
};

export const TearUpPaper: React.FC = () => {
  const { f } = useT();
  const { still } = useFx();
  const ease = (a: number, b: number) => {
    const t = interpolate(f, [a, b], [0, 1], clamp);
    return t * t * (3 - 2 * t);
  };
  const split = interpolate(f, [10, 42], [0, 1], clamp) ** 1.35;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Shot style={{ transform: `scale(${1.16 - 0.16 * ease(10, 46)})`, filter: `brightness(${0.62 + 0.38 * ease(12, 38)})` }} />
      {f < 46 && <Page src={staticFile(still as string)} pinch={ease(0, 12)} split={split} />}
    </AbsoluteFill>
  );
};
