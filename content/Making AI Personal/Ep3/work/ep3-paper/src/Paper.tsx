// Ep3 Part 3, paper-desk film: the 7 voiceover lines as one continuous desk of 16 panels.
// Look after Sydney's reference (2026-12-12): off-white paper, window-blind light, muted grade,
// typed lowercase text with a cursor, B&W photo cards, peach marker highlights, an orange
// hand-drawn circle, and a pull-back to the whole desk at the end.
// All timing comes from src/scene.json (tools/spec.py), which is keyed to the spoken words.
import React from "react";
import { AbsoluteFill, Easing, Freeze, Img, OffthreadVideo, interpolate, staticFile, useCurrentFrame } from "remotion";
import { loadFont as loadMono } from "@remotion/google-fonts/IBMPlexMono";
import { loadFont as loadSans } from "@remotion/google-fonts/Inter";
import scene from "./scene.json";

const { fontFamily: MONO } = loadMono("normal", { weights: ["400", "600"], subsets: ["latin"] });
const { fontFamily: SANS } = loadSans("normal", { weights: ["700", "800"], subsets: ["latin"] });

const INK = "#1d1d1b";
const PEACH = "#f2b48c";
const ORANGE = "#d4622a";
const BLUE = "#4c6ea8";
const GREY = "#7a766e";
const FPS = 30;

type El = { [k: string]: any };
const S = scene as any;
const PW: number = S.panel.w;
const PH: number = S.panel.h;
const COLS: number = S.panel.cols;
const SCREEN_Y: number = S.panel.screen_y;
const BEATS: { beat: string; line: string; start: number; dur: number }[] = S.beats;
const ROWS = Math.ceil(BEATS.length / COLS);
const PX: number = S.panel.pitch_x;
const PY: number = S.panel.pitch_y;
const DESK_W = (COLS - 1) * PX + PW;
const DESK_H = (ROWS - 1) * PY + PH;
const OVERVIEW_Y = 960; // the overview sits mid-screen: header and captions are gone by then

const easeOut = Easing.bezier(0.22, 1, 0.36, 1);
const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ramp = (t: number, a: number, b: number, ease = easeOut) => interpolate(t, [a, b], [0, 1], { ...clamp, easing: ease });

// snake order: row 0 left to right, row 1 right to left, ...
const panelPos = (i: number) => {
  const row = Math.floor(i / COLS);
  const col = row % 2 === 0 ? i % COLS : COLS - 1 - (i % COLS);
  return { x: col * PX, y: row * PY };
};

const activeIndex = (t: number) => {
  let a = 0;
  BEATS.forEach((b, i) => {
    if (t >= b.start - 0.05) a = i;
  });
  return a;
};

// camera: world point at the screen's panel centre, and a scale
const camera = (t: number) => {
  const PAN_IN = 0.3;
  const PAN_OUT = 0.28;
  let i = 0;
  BEATS.forEach((b, k) => {
    if (t >= b.start - PAN_IN) i = k;
  });
  const b = BEATS[i];
  const p = panelPos(i);
  let cx = p.x + PW / 2;
  let cy = p.y + PH / 2;
  if (i > 0) {
    const q = panelPos(i - 1);
    const k = ramp(t, b.start - PAN_IN, b.start + PAN_OUT, easeInOut);
    cx = q.x + PW / 2 + (cx - q.x - PW / 2) * k;
    cy = q.y + PH / 2 + (cy - q.y - PH / 2) * k;
  }
  // slow push-in inside a beat, eased back during the pan
  const inBeat = Math.max(0, Math.min(1, (t - b.start) / b.dur));
  let s = 1 + 0.035 * inBeat;
  if (i > 0 && t < b.start + PAN_OUT) {
    const prev = 1.035;
    const k = ramp(t, b.start - PAN_IN, b.start + PAN_OUT, easeInOut);
    s = prev + (s - prev) * k - Math.sin(k * Math.PI) * 0.04; // a small breath out mid-pan
  }
  // pull back to the whole desk
  const pb = S.pullback;
  const k = ramp(t, pb.t, pb.end - 0.05, easeInOut);
  const so = Math.min(1000 / DESK_W, 1560 / DESK_H);
  return {
    x: cx + (DESK_W / 2 - cx) * k,
    y: cy + (DESK_H / 2 - cy) * k,
    s: s + (so - s) * k,
    pull: k,
  };
};

// ---------- typed text ----------
const typed = (text: string, t: number, t0: number, cps = 28) => {
  if (t < t0) return "";
  const n = Math.floor((t - t0) * cps) + 1;
  return text.slice(0, n);
};

const Cursor: React.FC<{ on: boolean; size: number; color?: string }> = ({ on, size, color = INK }) => (
  <span style={{ opacity: on ? 1 : 0, color, marginLeft: size * 0.04 }}>_</span>
);

// ---------- elements ----------
const Card: React.FC<{ e: El; t: number; live: boolean }> = ({ e, t, live }) => {
  const k = ramp(t, e.t, e.t + 0.55);
  if (t < e.t) return null;
  const dx = e.from === "left" ? -180 : e.from === "right" ? 180 : 0;
  const dy = e.from === "up" ? 140 : 40;
  const rot = (e.rot ?? 0) * (1 + 1.6 * (1 - k));
  // the clip runs from clip_in when the card lands, looping on its own length
  const len: number = S.clips[e.src] - 0.25;
  const clipT = ((e.clip_in ?? 0) + (t - e.t)) % len;
  return (
    <div
      style={{
        position: "absolute",
        left: e.x + dx * (1 - k),
        top: e.y + dy * (1 - k),
        width: e.w,
        height: e.h,
        opacity: k,
        transform: `rotate(${rot}deg)`,
        background: "#f6f4ef",
        padding: 12,
        paddingBottom: 12,
        boxShadow: "0 22px 45px rgba(40,32,20,0.28), 0 3px 8px rgba(40,32,20,0.18)",
        boxSizing: "border-box",
      }}
    >
      <div style={{ width: "100%", height: "100%", overflow: "hidden", background: "#8f8b84", position: "relative" }}>
        {live ? (
          <Freeze frame={Math.floor(clipT * FPS)}>
          <OffthreadVideo
            src={staticFile(e.src)}
            muted
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              objectPosition: e.pos ?? "50% 50%",
              filter: "grayscale(1) contrast(1.12) brightness(1.04) sepia(0.12)",
            }}
          />
          </Freeze>
        ) : null}
        <div style={{ position: "absolute", inset: 0, boxShadow: "inset 0 0 60px rgba(0,0,0,0.25)" }} />
      </div>
      {e.tag ? (
        <div
          style={{
            position: "absolute",
            left: -8,
            bottom: 26,
            background: INK,
            color: "#f4f2ec",
            fontFamily: MONO,
            fontSize: 26,
            padding: "5px 12px",
            whiteSpace: "nowrap",
          }}
        >
          {typed(e.tag, t, e.t + 0.25, 30)}
        </div>
      ) : null}
    </div>
  );
};

const Label: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const k = ramp(t, e.t, e.t + 0.25);
  const size = e.size ?? 32;
  const txt = typed(e.text, t, e.t + 0.05, 30);
  const done = txt.length >= e.text.length;
  const blink = !done || Math.floor((t - e.t) * 2) % 2 === 0;
  const dark = !!e.dark;
  return (
    <div
      style={{
        position: "absolute",
        left: e.x,
        top: e.y,
        opacity: k,
        transform: `translateY(${(1 - k) * 12}px)`,
        background: dark ? INK : "rgba(246,244,239,0.88)",
        border: dark ? "none" : "1.5px solid #c4c0b6",
        color: dark ? "#f4f2ec" : INK,
        fontFamily: MONO,
        fontWeight: dark ? 600 : 400,
        fontSize: size,
        padding: `${size * 0.32}px ${size * 0.55}px`,
        whiteSpace: "pre",
        boxShadow: dark ? "0 12px 26px rgba(0,0,0,0.25)" : "0 6px 16px rgba(40,32,20,0.10)",
      }}
    >
      {/* the box takes its final width at once, the text types into it */}
      <span style={{ position: "relative" }}>
        <span style={{ visibility: "hidden" }}>{e.text}_</span>
        <span style={{ position: "absolute", left: 0, top: 0 }}>
          {txt}
          <Cursor on={blink && t - e.t < 2.2} size={size} color={dark ? "#f4f2ec" : INK} />
        </span>
      </span>
    </div>
  );
};

const Mono: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const size = e.size ?? 30;
  const txt = typed(e.text, t, e.t, 32);
  const done = txt.length >= e.text.length;
  return (
    <div
      style={{
        position: "absolute",
        left: e.x,
        top: e.y,
        fontFamily: MONO,
        fontSize: size,
        color: e.color ?? "#3b3934",
        whiteSpace: "pre",
      }}
    >
      {txt}
      <Cursor on={!done || (t - e.t < 1.5 && Math.floor((t - e.t) * 2) % 2 === 0)} size={size} color={e.color ?? "#3b3934"} />
    </div>
  );
};

const Big: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const size = e.size ?? 120;
  const k = e.settled ? 1 : ramp(t, e.t, e.t + 0.3);
  let text: string = e.text;
  if (e.count) {
    const c = e.count;
    const v = Math.round(c.to * ramp(t, e.t, e.t + c.dur, Easing.out(Easing.cubic)));
    text = `${c.prefix}${v}${c.suffix}`;
  }
  const hl = e.hl ? ramp(t, e.t + 0.12, e.t + 0.5) : 0;
  return (
    <div
      style={{
        position: "absolute",
        left: e.x,
        top: e.y,
        opacity: k,
        transform: `translateY(${(1 - k) * 22}px) scale(${0.94 + 0.06 * k})`,
        transformOrigin: "0% 100%",
        fontFamily: SANS,
        fontWeight: 800,
        fontSize: size,
        lineHeight: 1.1,
        letterSpacing: -size * 0.025,
        color: e.color ?? INK,
        whiteSpace: "pre",
        fontVariantNumeric: "tabular-nums",
      }}
    >
      {e.hl ? (
        <div
          style={{
            position: "absolute",
            left: -size * 0.06,
            top: size * 0.42,
            height: size * 0.6,
            width: `calc(${hl * 100}% + ${size * 0.12 * hl}px)`,
            background: PEACH,
            opacity: 0.85,
            transform: "skewX(-6deg) rotate(-1deg)",
            borderRadius: 4,
          }}
        />
      ) : null}
      <span style={{ position: "relative" }}>
        {/* keep the final width while counting, so the highlight does not jump */}
        <span style={{ visibility: "hidden" }}>{e.text}</span>
        <span style={{ position: "absolute", left: 0, top: 0 }}>{text}</span>
      </span>
    </div>
  );
};

const Bar: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const k = ramp(t, e.t, e.t + (e.dur ?? 0.5));
  return (
    <div style={{ position: "absolute", left: e.x, top: e.y, width: e.w * k, height: e.h, background: e.color ?? INK, borderRadius: 3 }} />
  );
};

const Stack: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const k0 = ramp(t, e.t, e.t + 0.35);
  let prevTo = 0;
  let filled = 0;
  const segs: React.ReactNode[] = [];
  (e.segs as El[]).forEach((s, i) => {
    if (t < s.t) return;
    const k = ramp(t, s.t, s.t + s.dur);
    const to = prevTo + (s.to - prevTo) * k;
    filled = Math.max(filled, to);
    const hatch = s.hatch
      ? "repeating-linear-gradient(135deg, rgba(255,255,255,0.13) 0 10px, rgba(255,255,255,0) 10px 22px)"
      : "none";
    segs.push(
      <div
        key={i}
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          bottom: 0,
          width: `${to * 100}%`,
          background: s.color,
          backgroundImage: hatch,
          zIndex: 10 - i,
        }}
      />,
    );
    const lk = ramp(t, s.t + s.dur * 0.6, s.t + s.dur + 0.2);
    const inside = s.to > 0.3;
    segs.push(
      <div
        key={`l${i}`}
        style={{
          position: "absolute",
          zIndex: 20,
          left: inside ? 22 : `calc(${to * 100}% + 18px)`,
          top: "50%",
          transform: "translateY(-50%)",
          fontFamily: inside ? MONO : SANS,
          fontWeight: inside ? 600 : 800,
          fontSize: e.label_size ?? 34,
          color: inside ? "#f4f2ec" : INK,
          opacity: lk * (i < e.segs.length - 1 && t > e.segs[i + 1]?.t ? 0 : 1),
          whiteSpace: "nowrap",
        }}
      >
        {s.label}
      </div>,
    );
    prevTo = s.to;
  });
  let rest: React.ReactNode = null;
  if (e.rest_label && t >= e.rest_t) {
    const rk = ramp(t, e.rest_t, e.rest_t + 0.35);
    rest = (
      <>
        <div style={{ position: "absolute", left: `${filled * 100}%`, right: 0, top: 0, bottom: 0, background: PEACH, opacity: 0.9 * rk }} />
        <div
          style={{
            position: "absolute",
            zIndex: 20,
            left: `calc(${filled * 100}% + 14px)`,
            top: "50%",
            transform: "translateY(-50%)",
            fontFamily: MONO,
            fontWeight: 600,
            fontSize: (e.label_size ?? 34) * 0.85,
            color: INK,
            opacity: rk,
            whiteSpace: "nowrap",
          }}
        >
          {typed(e.rest_label, t, e.rest_t, 30)}
        </div>
      </>
    );
  }
  return (
    <div
      style={{
        position: "absolute",
        left: e.x,
        top: e.y,
        width: e.w,
        height: e.h,
        opacity: k0,
        border: `2.5px solid ${INK}`,
        background: "rgba(246,244,239,0.55)",
        overflow: "hidden",
      }}
    >
      {segs}
      {rest}
    </div>
  );
};

const Strike: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const k = ramp(t, e.t, e.t + 0.22);
  return (
    <div
      style={{
        position: "absolute",
        left: e.x,
        top: e.y,
        width: e.w * k,
        height: 7,
        background: ORANGE,
        transform: "rotate(-3deg)",
        transformOrigin: "0 50%",
        borderRadius: 4,
      }}
    />
  );
};

// hand-drawn ellipse: one stroke, slightly irregular, overshooting its start
const Circle: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const k = ramp(t, e.t, e.t + 0.45, Easing.bezier(0.4, 0, 0.2, 1));
  const pts: string[] = [];
  const N = 64;
  const turns = 1.12;
  for (let i = 0; i <= N; i++) {
    const a = -Math.PI * 0.75 + (i / N) * Math.PI * 2 * turns;
    const wob = 1 + 0.035 * Math.sin(i * 0.9) + 0.05 * (i / N);
    const x = e.cx + Math.cos(a) * e.rx * wob;
    const y = e.cy + Math.sin(a) * e.ry * wob * (1 - 0.04 * (i / N));
    pts.push(`${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`);
  }
  const len = 2 * Math.PI * Math.sqrt((e.rx * e.rx + e.ry * e.ry) / 2) * turns * 1.05;
  return (
    <svg style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }} width={PW} height={PH}>
      <path
        d={pts.join(" ")}
        fill="none"
        stroke={ORANGE}
        strokeWidth={6}
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={len}
        strokeDashoffset={len * (1 - k)}
        opacity={0.92}
      />
    </svg>
  );
};

const Timeline: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const k = ramp(t, e.t, e.t + 0.45);
  const n = e.ticks.length;
  const tx = (i: number) => (e.w * i) / (n - 1);
  const mk = ramp(t, e.marker_t, e.marker_t + 0.25);
  const mv = ramp(t, e.move_t, e.move_t + 0.6, easeInOut);
  const sp = ramp(t, e.span_t, e.span_t + 0.4);
  const mx = tx(0) + (tx(2) - tx(0)) * mv;
  return (
    <div style={{ position: "absolute", left: e.x, top: e.y, width: e.w, height: 200 }}>
      {/* the 2028 to 2029 window */}
      <div style={{ position: "absolute", left: tx(2), top: -6, width: (tx(3) - tx(2)) * sp, height: 12, background: PEACH }} />
      <div style={{ position: "absolute", left: 0, top: -1.5, width: e.w * k, height: 3, background: INK }} />
      {e.ticks.map((s: string, i: number) => {
        const tk = ramp(t, e.t + 0.08 * i, e.t + 0.08 * i + 0.25);
        return (
          <React.Fragment key={i}>
            <div style={{ position: "absolute", left: tx(i) - 1.5, top: -14, width: 3, height: 28, background: INK, opacity: tk }} />
            <div
              style={{
                position: "absolute",
                left: tx(i),
                top: 30,
                transform: "translateX(-50%)",
                fontFamily: MONO,
                fontSize: 28,
                color: i >= 2 ? INK : GREY,
                fontWeight: i >= 2 && sp > 0.5 ? 600 : 400,
                opacity: tk,
              }}
            >
              {s}
            </div>
          </React.Fragment>
        );
      })}
      {t >= e.marker_t ? (
        <div
          style={{
            position: "absolute",
            left: mx,
            top: -98,
            transform: `translateX(-50%) scale(${0.8 + 0.2 * mk})`,
            opacity: mk,
            background: INK,
            color: "#f4f2ec",
            fontFamily: MONO,
            fontWeight: 600,
            fontSize: 36,
            padding: "8px 18px",
          }}
        >
          {e.marker}
          <div
            style={{
              position: "absolute",
              left: "50%",
              bottom: -14,
              marginLeft: -10,
              width: 0,
              height: 0,
              borderLeft: "10px solid transparent",
              borderRight: "10px solid transparent",
              borderTop: `14px solid ${INK}`,
            }}
          />
        </div>
      ) : null}
    </div>
  );
};

const QBox: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const k = ramp(t, e.t, e.t + 0.35, Easing.out(Easing.back(1.6)));
  return (
    <div
      style={{
        position: "absolute",
        left: e.x,
        top: e.y,
        width: e.size,
        height: e.size,
        background: "#2a2927",
        borderRadius: 14,
        transform: `scale(${k})`,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "#f4f2ec",
        fontFamily: SANS,
        fontWeight: 800,
        fontSize: e.size * 0.55,
        boxShadow: "0 18px 36px rgba(0,0,0,0.3)",
      }}
    >
      ?
    </div>
  );
};

const Chart: React.FC<{ e: El; t: number }> = ({ e, t }) => {
  if (t < e.t) return null;
  const k = ramp(t, e.t, e.t + 0.4);
  const P = (p: number[]) => [p[0] * e.w, p[1] * e.h];
  const seg = (st: El) => {
    const kk = ramp(t, st.t, st.t + st.dur, easeInOut);
    if (t < st.t) return null;
    const pts = (st.pts as number[][]).map(P);
    const d = pts.map((p, i) => `${i ? "L" : "M"}${p[0]},${p[1]}`).join(" ");
    let len = 0;
    for (let i = 1; i < pts.length; i++) len += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    return <path d={d} fill="none" stroke={INK} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={len} strokeDashoffset={len * (1 - kk)} />;
  };
  return (
    <div style={{ position: "absolute", left: e.x, top: e.y, width: e.w, height: e.h }}>
      <svg width={e.w} height={e.h} style={{ position: "absolute", overflow: "visible" }}>
        <line x1={0} y1={0} x2={0} y2={e.h * k} stroke="#9a968d" strokeWidth={2.5} />
        <line x1={0} y1={e.h} x2={e.w * k} y2={e.h} stroke="#9a968d" strokeWidth={2.5} />
        {e.ticks.map((_: string, i: number) => {
          const x = (e.w * i) / (e.ticks.length - 1);
          return <line key={i} x1={x} y1={e.h - 10} x2={x} y2={e.h + 10} stroke="#9a968d" strokeWidth={2.5} opacity={k} />;
        })}
        {seg(e.stage1)}
        {seg(e.stage2)}
      </svg>
      {e.ticks.map((s: string, i: number) => (
        <div
          key={i}
          style={{
            position: "absolute",
            left: (e.w * i) / (e.ticks.length - 1),
            top: e.h + 18,
            transform: "translateX(-50%)",
            fontFamily: MONO,
            fontSize: 26,
            color: GREY,
            opacity: k,
          }}
        >
          {s}
        </div>
      ))}
      {(e.notes as El[]).map((n, i) =>
        t >= n.t ? (
          <div key={i} style={{ position: "absolute", left: n.x * e.w, top: n.y * e.h - 36, fontFamily: MONO, fontSize: 30, color: INK, whiteSpace: "pre" }}>
            {typed(n.text, t, n.t, 30)}
          </div>
        ) : null,
      )}
    </div>
  );
};

const Element: React.FC<{ e: El; t: number; live: boolean }> = ({ e, t, live }) => {
  switch (e.type) {
    case "card":
      return <Card e={e} t={t} live={live} />;
    case "label":
      return <Label e={e} t={t} />;
    case "mono":
      return <Mono e={e} t={t} />;
    case "big":
      return <Big e={e} t={t} />;
    case "bar":
      return <Bar e={e} t={t} />;
    case "stack":
      return <Stack e={e} t={t} />;
    case "strike":
      return <Strike e={e} t={t} />;
    case "circle":
      return <Circle e={e} t={t} />;
    case "timeline":
      return <Timeline e={e} t={t} />;
    case "qbox":
      return <QBox e={e} t={t} />;
    case "chart":
      return <Chart e={e} t={t} />;
    default:
      return null;
  }
};

// thin dashed connectors between consecutive panels, like the reference's network lines
const Connectors: React.FC<{ t: number }> = ({ t }) => (
  <svg style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }} width={DESK_W} height={DESK_H}>
    {BEATS.slice(1).map((b, i) => {
      const a = panelPos(i);
      const c = panelPos(i + 1);
      const k = ramp(t, b.start - 0.3, b.start + 0.3);
      const x1 = a.x + PW / 2 + (c.x - a.x) * 0.38;
      const y1 = a.y + PH / 2 + (c.y - a.y) * 0.38 + (c.y === a.y ? 380 : 0);
      const x2 = a.x + PW / 2 + (c.x - a.x) * 0.62;
      const y2 = a.y + PH / 2 + (c.y - a.y) * 0.62 + (c.y === a.y ? 380 : 0);
      return (
        <line key={i} x1={x1} y1={y1} x2={x1 + (x2 - x1) * k} y2={y1 + (y2 - y1) * k} stroke="#a9a59c" strokeWidth={3} strokeDasharray="10 12" />
      );
    })}
  </svg>
);

// ---------- screen-space layers ----------
const Header: React.FC<{ t: number }> = ({ t }) => {
  let ch = S.chapters[0];
  for (const c of S.chapters) if (t >= c.t) ch = c;
  const fadeOut = 1 - ramp(t, S.pullback.t, S.pullback.t + 0.35);
  return (
    <div style={{ position: "absolute", left: 80, top: 205, width: 920, opacity: fadeOut }}>
      <div style={{ fontFamily: MONO, fontSize: 28, color: "#8a867e" }}>the memory saga</div>
      <div style={{ fontFamily: MONO, fontSize: 28, color: "#5a5750", marginTop: 4 }}>
        <span style={{ color: BLUE, fontWeight: 600 }}>{ch.num}</span>
        {"  "}
        {typed(ch.name, t, ch.t, 22)}
      </div>
      <div style={{ position: "absolute", right: 0, top: 0, fontFamily: MONO, fontSize: 28, color: "#8a867e" }}>part 3</div>
      <div style={{ height: 1.5, background: "#bdb9b0", marginTop: 16 }} />
    </div>
  );
};

type Chunk = { words: { w: string; t: number; e: number; bold: boolean }[]; start: number; end: number };
const BOLD = new Set<string>(S.bold);
const chunks: Chunk[] = (() => {
  const out: Chunk[] = [];
  let cur: Chunk["words"] = [];
  const W = S.words as { w: string; t: number; e: number; line: string }[];
  const len = (ws: Chunk["words"]) => ws.reduce((a, x) => a + x.w.length + 1, 0);
  W.forEach((x, i) => {
    const w = x.w.toLowerCase();
    cur.push({ w, t: x.t, e: x.e, bold: BOLD.has(w) });
    const next = W[i + 1];
    const end = /[.?]$/.test(w) || !next || next.line !== x.line;
    const comma = /,$/.test(w) && len(cur) > 34;
    const hard = len(cur) > 62;
    if (end || comma || hard) {
      out.push({ words: cur, start: cur[0].t, end: 0 });
      cur = [];
    }
  });
  out.forEach((c, i) => (c.end = i + 1 < out.length ? out[i + 1].start - 0.04 : S.total));
  return out;
})();

const Captions: React.FC<{ t: number }> = ({ t }) => {
  const c = chunks.find((x) => t >= x.start - 0.06 && t < x.end);
  if (!c) return null;
  const fade = 1 - ramp(t, S.pullback.t + 0.1, S.pullback.t + 0.4);
  let typing = false;
  const spans = c.words.map((x, i) => {
    const span = Math.min(0.3, Math.max(0.1, x.e - x.t));
    const n = t < x.t ? 0 : Math.min(x.w.length, Math.floor(((t - x.t) / span) * x.w.length) + 1);
    if (n > 0 && n < x.w.length) typing = true;
    return (
      <span key={i} style={{ fontWeight: x.bold ? 600 : 400, color: x.bold ? INK : "#5e5b55" }}>
        {n > 0 ? x.w.slice(0, n) + (i < c.words.length - 1 && n === x.w.length ? " " : "") : ""}
      </span>
    );
  });
  const blink = typing || Math.floor(t * 2.4) % 2 === 0;
  return (
    <div
      style={{
        position: "absolute",
        left: 80,
        top: 1240,
        width: 920,
        fontFamily: MONO,
        fontSize: 40,
        lineHeight: 1.38,
        opacity: fade,
      }}
    >
      {spans}
      <Cursor on={blink} size={40} />
    </div>
  );
};

// window-blind light: soft diagonal bars of shadow over everything, drifting slowly
const Light: React.FC<{ t: number }> = ({ t }) => {
  const drift = Math.sin(t * 0.09) * 26 + t * 0.6;
  return (
    <>
      <AbsoluteFill style={{ overflow: "hidden", mixBlendMode: "multiply", pointerEvents: "none" }}>
        <div
          style={{
            position: "absolute",
            left: -700,
            top: -500,
            width: 2600,
            height: 3200,
            transform: `rotate(-32deg) translateX(${drift}px)`,
            background:
              "repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0) 150px, rgba(92,84,72,0.30) 190px, rgba(92,84,72,0.30) 300px, rgba(255,255,255,0) 340px, rgba(255,255,255,0) 380px)",
            filter: "blur(26px)",
          }}
        />
      </AbsoluteFill>
      {/* warm window light from the top left, falling off to the bottom right */}
      <AbsoluteFill
        style={{
          background: "radial-gradient(120% 80% at 15% 8%, rgba(255,244,222,0.30) 0%, rgba(255,244,222,0) 55%)",
          mixBlendMode: "screen",
        }}
      />
      <AbsoluteFill style={{ boxShadow: "inset 0 0 260px rgba(60,50,38,0.28)" }} />
    </>
  );
};

export const Paper: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const cam = camera(t);
  const act = activeIndex(t);
  return (
    <AbsoluteFill style={{ background: "#dcd9d2", filter: "sepia(0.07) saturate(0.88) contrast(1.02)" }}>
      <Img src={staticFile("paper.png")} style={{ position: "absolute", width: 1080, height: 1920 }} />
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          transformOrigin: "0 0",
          transform: `translate(540px, ${SCREEN_Y + PH / 2 + (OVERVIEW_Y - SCREEN_Y - PH / 2) * cam.pull}px) scale(${cam.s}) translate(${-cam.x}px, ${-cam.y}px)`,
        }}
      >
        <Connectors t={t} />
        {BEATS.map((b, i) => {
          const p = panelPos(i);
          const near = Math.abs(i - act) <= 1 || cam.pull > 0;
          return (
            <div key={b.beat} style={{ position: "absolute", left: p.x, top: p.y, width: PW, height: PH }}>
              {(S.panels[b.beat] as El[]).map((e, k) => (
                <Element key={k} e={e} t={t} live={near} />
              ))}
            </div>
          );
        })}
      </div>
      <Header t={t} />
      <Captions t={t} />
      <Light t={t} />
    </AbsoluteFill>
  );
};
