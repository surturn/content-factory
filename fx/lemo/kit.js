/* Overlay kit for hand-made Lemo-Opuscar pages.
   Draws the events fx/overlays.py builds (the same dicts the remotion engine reads
   from props.json). All timing is worked out in Python; this file only looks values
   up by time and draws. Copy it into a page folder with: python tools/lemo_kit.py <page>
   then add <script src="kit.js"></script> before the page's own script.
   A classic script on purpose: pages load it with <script>, node tests require() it. */
(function (root) {
  "use strict";
  const KIT = {};

  // The Visual Investigation page's look (Ep4 v6 to Ep7). Override per call with `o`.
  KIT.STYLE = {
    bg: "#0B0C0E", ink: "#ECEAE4", dim: "#8B9097", accent: "#FF4A2E",
    heavy: '"Arial Black", sans-serif', mono: "Consolas, monospace", sans: "Arial, sans-serif",
  };

  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const seg = (t, a, d) => clamp((t - a) / d);
  const ease = (v) => 1 - Math.pow(1 - v, 3);
  KIT.ease = ease;

  /* Text of the last step at or before t; null before the first. steps: [[t, text], ...] */
  KIT.stepAt = function (steps, t) {
    let text = null;
    for (const [t0, s] of steps) {
      if (t0 > t) break;
      text = s;
    }
    return text;
  };

  const live = (ev, t) => t >= ev.start && t <= ev.end;

  /* Palette (issue #18). palette: {tag: "#rrggbb"} from build.py's check_palette. */
  KIT.colour = function (palette, tag, fallback) {
    if (tag === null || tag === undefined) return fallback;
    if (!palette || !(tag in palette)) {
      throw new Error(`tag "${tag}" is not in the palette; known: ${Object.keys(palette || {}).sort().join(", ") || "none"}`);
    }
    return palette[tag];
  };

  /* Colour for a caption word at film time t: the tagged span it falls in, else fallback. */
  KIT.tagColourAt = function (spans, t, fallback) {
    for (const s of spans || []) if (t >= s.start && t < s.end) return s.color;
    return fallback;
  };

  /* Counter (issue #17): a big number on a dark slab that counts up and lands on the word.
     o: x, y (centre), size, max (widest the number may be), ink, accent. */
  KIT.drawCounter = function (x, t, ev, o = {}) {
    if (!live(ev, t)) return;
    const S = KIT.STYLE, cx = o.x || 540, cy = o.y || 700, max = o.max || 880;
    const accent = KIT.colour(o.palette, ev.tag, o.accent || S.accent);
    let size = o.size || 170;
    x.save();
    x.font = `900 ${size}px ${S.heavy}`;
    // The widest text it will show sets the slab once, so the slab does not jitter while counting.
    const widest = Math.max(...ev.steps.map((st) => x.measureText(st[1]).width));
    if (widest > max) { size *= max / widest; x.font = `900 ${size}px ${S.heavy}`; }
    const w = Math.min(widest, max), h = size * 1.3, left = cx - w / 2 - 34;
    x.globalAlpha = seg(t, ev.start, 0.08);
    x.fillStyle = "rgba(11,12,14,0.92)";
    x.fillRect(left, cy - h / 2, w + 68, h);
    x.fillStyle = accent;
    x.fillRect(left, cy + h / 2 - 8, (w + 68) * ease(seg(t, ev.start, 0.4)), 8);
    if (ev.label) {
      x.font = `600 30px ${S.mono}`; x.fillStyle = ev.tag ? accent : S.dim;
      x.textAlign = "left"; x.textBaseline = "alphabetic";
      x.fillText(ev.label.toUpperCase(), left, cy - h / 2 - 18);
    }
    x.font = `900 ${size}px ${S.heavy}`; x.fillStyle = o.ink || S.ink;
    x.textAlign = "center"; x.textBaseline = "middle";
    x.fillText(KIT.stepAt(ev.steps, t) ?? ev.steps[0][1], cx, cy);
    x.restore();
  };

  /* Linear between [t, value] keyframes, 0 before the first and after the last. */
  KIT.lerpAt = function (keys, t) {
    if (!keys || keys.length < 2 || t <= keys[0][0] || t >= keys[keys.length - 1][0]) return 0;
    for (let i = 1; i < keys.length; i++) {
      const [t1, v1] = keys[i];
      if (t <= t1) {
        const [t0, v0] = keys[i - 1];
        return v0 + (v1 - v0) * (t - t0) / (t1 - t0);
      }
    }
    return 0;
  };

  /* Focus (issue #20): dim and blur everything drawn so far (the capture), so the card
     drawn after it stands out. Call it after the capture and before the card. */
  let focusCanvas = null;
  KIT.drawFocus = function (x, t, ev) {
    const k = KIT.lerpAt(ev.keys, t);
    if (k <= 0) return;
    const { width, height } = x.canvas;
    if (!focusCanvas || focusCanvas.width !== width || focusCanvas.height !== height) {
      focusCanvas = typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(width, height)
        : Object.assign(document.createElement("canvas"), { width, height });
    }
    const copy = focusCanvas.getContext("2d");
    copy.clearRect(0, 0, width, height);
    copy.drawImage(x.canvas, 0, 0);
    x.save();
    x.setTransform(1, 0, 0, 1, 0, 0);
    // Fill first, so the blurred edges fade into the page colour, not into transparency.
    x.fillStyle = KIT.STYLE.bg;
    x.fillRect(0, 0, width, height);
    x.filter = `blur(${ev.blur * k}px) brightness(${1 - ev.dim * k})`;
    x.drawImage(focusCanvas, 0, 0);
    x.filter = "none";
    x.restore();
  };

  /* Point on a cubic Bezier [p0, p1, p2, p3] at u (0..1). */
  KIT.bezierAt = function (c, u) {
    const v = 1 - u, a = v * v * v, b = 3 * v * v * u, d = 3 * v * u * u, e = u * u * u;
    return [a * c[0][0] + b * c[1][0] + d * c[2][0] + e * c[3][0],
            a * c[0][1] + b * c[1][1] + d * c[2][1] + e * c[3][1]];
  };

  /* Caption arrow (issue #21): the outro line, and an arrow drawn down to the post caption.
     Geometry (curve, head, text_box) comes from fx/overlays.py. The page stops drawing its
     own captions from ev.start: this line repeats what is said. */
  KIT.drawCaptionArrow = function (x, t, ev, o = {}) {
    if (!live(ev, t)) return;
    const S = KIT.STYLE, accent = KIT.colour(o.palette, ev.tag, o.accent || S.accent);
    const p = clamp((t - ev.start) / ev.draw);
    const bob = p < 1 ? 0 : Math.sin((t - ev.start - ev.draw) / 1.2 * 2 * Math.PI) * 6;
    const [x0, y0, x1, y1] = ev.text_box;
    x.save();
    x.translate(0, bob);
    x.globalAlpha = seg(t, ev.start, 0.15);
    let size = ev.size;
    x.font = `900 ${size}px ${S.heavy}`;
    const w = x.measureText(ev.text).width;
    if (w > x1 - x0) { size *= (x1 - x0) / w; x.font = `900 ${size}px ${S.heavy}`; }
    x.textAlign = "center"; x.textBaseline = "middle";
    x.shadowColor = "rgba(0,0,0,0.85)"; x.shadowBlur = 18; x.shadowOffsetY = 4;
    x.fillStyle = o.ink || S.ink;
    x.fillText(ev.text, (x0 + x1) / 2, (y0 + y1) / 2);
    x.shadowBlur = 10;
    x.strokeStyle = accent; x.lineWidth = 12; x.lineCap = "round"; x.lineJoin = "round";
    x.beginPath();
    const n = Math.max(1, Math.round(40 * p));
    for (let i = 0; i <= n; i++) {
      const [px, py] = KIT.bezierAt(ev.curve, (i / n) * p);
      if (i === 0) x.moveTo(px, py); else x.lineTo(px, py);
    }
    x.stroke();
    if (p >= 1) {
      x.beginPath();
      ev.head.forEach(([hx, hy], i) => (i === 0 ? x.moveTo(hx, hy) : x.lineTo(hx, hy)));
      x.stroke();
    }
    x.restore();
  };

  /* Ease out with a small overshoot, for things that pop in. */
  KIT.easeOutBack = function (v) {
    const c1 = 1.70158, c3 = c1 + 1;
    return 1 + c3 * Math.pow(v - 1, 3) + c1 * Math.pow(v - 1, 2);
  };

  /* Lines of `text` no wider than `max` at the current font. */
  const wrap = (x, text, max) => {
    const lines = [];
    for (const word of text.split(" ")) {
      const line = lines.length ? `${lines[lines.length - 1]} ${word}` : word;
      if (lines.length && x.measureText(line).width <= max) lines[lines.length - 1] = line;
      else lines.push(word);
    }
    return lines;
  };

  /* Interjection (issue #19): a grey "viewer" chat bubble, left edge at 8%, top at 44%. */
  KIT.drawInterjection = function (x, t, ev, o = {}) {
    if (!live(ev, t)) return;
    const S = KIT.STYLE, W = x.canvas.width, H = x.canvas.height;
    const label = KIT.colour(o.palette, ev.tag, S.dim);
    const left = 0.08 * W, top = 0.44 * H, padX = 40, padY = 28, size = 56, lead = size * 1.15;
    x.save();
    x.font = `700 ${size}px ${S.sans}`;
    const lines = wrap(x, ev.text, 0.72 * W - 2 * padX);
    const w = Math.max(...lines.map((l) => x.measureText(l).width)) + 2 * padX;
    const h = lines.length * lead + 2 * padY;
    const k = KIT.easeOutBack(seg(t, ev.start, 0.25));
    x.globalAlpha = Math.min(seg(t, ev.start, 0.12), clamp((ev.end - t) / 0.2));
    // Pop in from the bubble's bottom left corner, where the tail is.
    x.translate(left, top + h);
    x.rotate((-2 * (1 - Math.min(1, k)) * Math.PI) / 180);
    x.scale(0.6 + 0.4 * k, 0.6 + 0.4 * k);
    x.translate(-left, -(top + h));
    x.font = `600 24px ${S.sans}`; x.fillStyle = label;
    x.textAlign = "left"; x.textBaseline = "alphabetic";
    if ("letterSpacing" in x) x.letterSpacing = "3px";
    x.fillText("VIEWER", left + 6, top - 12);
    if ("letterSpacing" in x) x.letterSpacing = "0px";
    x.shadowColor = "rgba(0,0,0,0.35)"; x.shadowBlur = 40; x.shadowOffsetY = 18;
    x.fillStyle = "#E9E9EB";
    x.beginPath();
    x.roundRect(left, top, w, h, 44);
    x.fill();
    x.shadowColor = "transparent";
    x.beginPath();   // the tail, bottom left
    x.moveTo(left + 10, top + h - 34);
    x.bezierCurveTo(left + 10, top + h - 16, left + 2, top + h - 6, left - 8, top + h);
    x.bezierCurveTo(left + 10, top + h, left + 24, top + h - 6, left + 32, top + h - 20);
    x.closePath();
    x.fill();
    x.font = `700 ${size}px ${S.sans}`; x.fillStyle = "#111111"; x.textBaseline = "middle";
    lines.forEach((l, i) => x.fillText(l, left + padX, top + padY + lead * (i + 0.5)));
    x.restore();
  };

  /* Icon strip and open-loop ring (issue #16). Same layout and states as
     remotion/src/effects/strip.ts; the states come from fx/overlays.py loop_timeline. */
  const STRIP = { top: 1020, h: 150, icon: 96, gap: 36, pad: 48, ring: 120, ringGap: 24, stroke: 14, pop: 0.3,
    pill: "#F2F0EA", red: "#FF3B30" };
  KIT.STRIP = STRIP;

  /* The ring's state at t: the last timeline entry at or before t, hidden before the first. */
  KIT.loopAt = function (ev, t) {
    let hit = { state: "hidden", since: 0 };
    for (const e of (ev && ev.timeline) || []) if (t >= e.t) hit = { state: e.state, since: t - e.t };
    return hit;
  };

  const iconsIn = (strip, t) => ((strip && strip.items) || []).map((it) => ease(clamp((t - it.t) / STRIP.pop)));

  KIT.stripLayout = function (strip, loop, t) {
    const showStrip = !!strip && t >= strip.start && t <= strip.end;
    const showRing = !!loop && KIT.loopAt(loop, t).state !== "hidden" && t <= loop.end;
    const n = showStrip ? iconsIn(strip, t).reduce((a, b) => a + b, 0) : 0;
    const pillW = showStrip ? n * STRIP.icon + Math.max(0, n - 1) * STRIP.gap + 2 * STRIP.pad : 0;
    const group = pillW + (showRing ? (showStrip ? STRIP.ringGap : 0) + STRIP.ring : 0);
    const left = (1080 - group) / 2;
    return { showStrip, showRing, left, pillW,
      ringX: showStrip ? left + pillW + STRIP.ringGap + STRIP.ring / 2 : 540,
      fade: strip ? clamp((strip.end - t) / 0.3) : 1 };
  };

  KIT.ringAt = function (loop, t) {
    const { state, since } = KIT.loopAt(loop, t);
    const tl = (loop && loop.timeline) || [];
    const at = (s) => { const e = tl.find((x) => x.state === s); return e ? e.t : undefined; };
    const spinFrom = at("spinning") ?? 0, closeAt = at("closing") ?? t;
    const spun = -90 + (360 * Math.max(0, Math.min(t, closeAt) - spinFrom)) / 1.2;
    switch (state) {
      case "opening": return { arc: 300 * ease(clamp(since / 0.4)), rot: -90, scale: 1, opacity: 1 };
      case "spinning": return { arc: 300, rot: spun, scale: 1, opacity: 1 };
      case "closing": return { arc: 300 + 60 * ease(clamp(since / 0.4)), rot: spun,
        scale: 1 + 0.15 * Math.sin(Math.PI * clamp(since / 0.4)), opacity: 1 };
      case "closed": return { arc: 360, rot: spun, scale: 1, opacity: 1 };
      case "gone": return { arc: 360, rot: spun, scale: 1, opacity: 1 - clamp(since / 0.3) };
      default: return { arc: 0, rot: -90, scale: 1, opacity: 0 };
    }
  };

  /* {name: Image} for the strip's svgs, drawn in `colour`. Await it before window.READY. */
  KIT.loadIcons = function (svgs, colour = "#111") {
    const entries = Object.entries(svgs || {}).map(([name, svg]) => new Promise((ok, fail) => {
      const img = new Image();
      img.onload = () => ok([name, img]);
      img.onerror = () => fail(new Error("icon did not load: " + name));
      img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg.replace(/currentColor/g, colour));
    }));
    return Promise.all(entries).then(Object.fromEntries);
  };

  /* The strip. o.loop: the ring's event, so the pill leaves room for it. */
  KIT.drawStrip = function (x, t, ev, imgs, o = {}) {
    const L = KIT.stripLayout(ev, o.loop, t);
    if (!L.showStrip) return;
    const pops = iconsIn(ev, t);
    x.save();
    x.globalAlpha = L.fade;
    x.shadowColor = "rgba(0,0,0,0.35)"; x.shadowBlur = 40; x.shadowOffsetY = 16;
    x.fillStyle = STRIP.pill;
    x.beginPath(); x.roundRect(L.left, STRIP.top, L.pillW, STRIP.h, STRIP.h / 2); x.fill();
    x.shadowColor = "transparent";
    ev.items.forEach((it, i) => {
      const k = pops[i];
      if (k <= 0) return;
      const ix = L.left + STRIP.pad + i * (STRIP.icon + STRIP.gap), iy = STRIP.top + 14;
      x.save();
      x.translate(ix + STRIP.icon / 2, iy + STRIP.icon * 0.6); x.scale(k, k); x.translate(-(ix + STRIP.icon / 2), -(iy + STRIP.icon * 0.6));
      x.drawImage(imgs[it.icon], ix, iy, STRIP.icon, STRIP.icon);
      x.font = `700 22px ${KIT.STYLE.mono}`; x.fillStyle = "#4A4D52";
      x.textAlign = "center"; x.textBaseline = "top";
      x.fillText(it.label, ix + STRIP.icon / 2, iy + STRIP.icon + 2);
      x.restore();
    });
    x.restore();
  };

  /* The ring. o.strip: the strip's event, for its position; o.accent: a colour other than red. */
  KIT.drawLoop = function (x, t, ev, o = {}) {
    const L = KIT.stripLayout(o.strip, ev, t);
    if (!L.showRing) return;
    const g = KIT.ringAt(ev, t), r = STRIP.ring / 2 - STRIP.stroke / 2, cy = STRIP.top + STRIP.h / 2;
    x.save();
    x.globalAlpha = g.opacity * L.fade;
    x.translate(L.ringX, cy); x.scale(g.scale, g.scale);
    x.shadowColor = "rgba(0,0,0,0.45)"; x.shadowBlur = 14; x.shadowOffsetY = 6;
    x.strokeStyle = o.accent || STRIP.red; x.lineWidth = STRIP.stroke; x.lineCap = "round";
    const a0 = (g.rot * Math.PI) / 180;
    x.beginPath(); x.arc(0, 0, r, a0, a0 + (g.arc * Math.PI) / 180); x.stroke();
    x.restore();
  };

  /* Verdict stamp (issue #23): same look as remotion/src/effects/Verdict.tsx. The right edge is
     anchored (o.right, default 1030) and o.y is the centre (default 360), so a long verdict stays
     in the frame and the tilted top corner stays below the 260 px top bar. */
  KIT.drawVerdict = function (x, t, ev, o = {}) {
    if (t < ev.start || t > ev.end) return;
    const s = t - ev.start, land = 0.25, k = clamp(s / land);
    const scale = 1.6 - 0.6 * k * k;                                    // ease in: a stamp comes down
    const shake = s >= land && s < land + 2 / 30 ? (s < land + 1 / 30 ? 5 : -5) : 0;
    const alpha = Math.min(clamp(s / 0.1), clamp((ev.end - t) / 0.2));
    x.save();
    x.globalAlpha = alpha;
    x.letterSpacing = "4px";
    x.font = `800 54px ${KIT.STYLE.sans}`;
    const vw = x.measureText(ev.verdict).width;
    x.letterSpacing = "2px";
    x.font = `600 24px ${KIT.STYLE.sans}`;
    const nw = ev.note ? x.measureText(ev.note).width : 0;
    const w = Math.max(vw, nw) + 2 * 26 + 12, h = 54 + (ev.note ? 8 + 29 : 0) + 2 * 14 + 12;
    x.translate((o.right || 1030) - w / 2 + shake, o.y || 360);
    x.rotate((-6 * Math.PI) / 180);
    x.scale(scale, scale);
    x.shadowColor = "rgba(0,0,0,0.45)"; x.shadowBlur = 34; x.shadowOffsetY = 14;
    x.fillStyle = "rgba(11,12,14,0.85)";
    x.beginPath(); x.roundRect(-w / 2, -h / 2, w, h, 14); x.fill();
    x.shadowColor = "transparent";
    x.strokeStyle = ev.colour; x.lineWidth = 6;
    x.beginPath(); x.roundRect(-w / 2 + 3, -h / 2 + 3, w - 6, h - 6, 11); x.stroke();
    x.fillStyle = ev.colour; x.textAlign = "center"; x.textBaseline = "top";
    const top = -h / 2 + 6 + 14;
    x.letterSpacing = "4px"; x.font = `800 54px ${KIT.STYLE.sans}`;
    x.fillText(ev.verdict, 2, top);                                     // +2: half the trailing spacing
    if (ev.note) {
      x.letterSpacing = "2px"; x.font = `600 24px ${KIT.STYLE.sans}`;
      x.fillText(ev.note, 1, top + 54 + 8);
    }
    x.restore();
  };

  if (typeof module !== "undefined" && module.exports) module.exports = KIT; else root.KIT = KIT;
})(typeof window !== "undefined" ? window : globalThis);
