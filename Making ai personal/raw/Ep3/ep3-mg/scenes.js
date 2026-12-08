// scenes.js: the 17 Part 1 beats of Ep3 ("Making AI Personal, Not Boring"), Dark Tech Keynote.
// Frame 1080x1920. Graphics live in 240..1060 px; 1100..1260 is the reel's caption band and stays
// empty; nothing below it but stage. Every land time is a spoken word from beats/part1.json.
// Every figure on screen comes from the Ep3 fact sheet (EP3-scripts-and-clip-map.md, section 4).
import * as E from './engine.js';
const { clamp, lerp, seg, eo, ei, eio, back, hash, TAU } = E;

const W = 1080, H = 1920, CX = 540, F = 1 / 30;
const PAL = E.PAL;
E.setAccent('#FFD400');                                   // caption yellow: the one accent (Sydney's device)
Object.assign(PAL, { surf: '#141416', surf2: '#1B1C21', surf3: '#26272E' });   // the logo cards' dark
const INK = '#141416';

// ───────────────────────── setup: logos ─────────────────────────
const IMG = {};
export async function setup() {
  const names = ['samsung', 'skhynix', 'micron', 'microsoft', 'meta', 'openai'];
  await Promise.all(names.map(n => new Promise((ok, no) => {
    const im = new Image(); im.onload = () => { IMG[n] = im; ok(); }; im.onerror = () => no(new Error(`logo ${n}`));
    im.src = `assets/logos/${n}_on-dark.png`;
  })));
}

// ───────────────────────── helpers ─────────────────────────
const norm = w => w.toLowerCase().replace(/[^a-z0-9%]/g, '');
/** start time (s, inside the beat) of the n-th occurrence of a spoken word */
function wt(b, word, n = 0) {
  const k = norm(word); let c = 0;
  for (const x of b.words) if (norm(x.w) === k) { if (c === n) return x.t; c++; }
  throw new Error(`word "${word}" #${n} not in beat ${b.beat}`);
}
function stage(g) { E.bg(g); E.grid(g, { ox: CX, oy: 960 }); }
function finish(g) { E.vignette(g, 0.5); }
function txt(g, s, x, y, o = {}) {
  const { px = 40, wt: w = 500, fam = 'ui', color = PAL.text, align = 'center', track = 0, alpha = 1 } = o;
  if (alpha <= 0) return;
  g.save(); g.globalAlpha *= alpha; g.font = E.font(px, w, fam); g.fillStyle = color; g.textAlign = align; g.textBaseline = 'alphabetic';
  if (g.letterSpacing !== undefined) g.letterSpacing = `${track}px`;
  g.fillText(s, x + (align === 'center' ? track / 2 : 0), y); g.restore();
}
const mono = (g, s, x, y, o = {}) => txt(g, s.toUpperCase(), x, y, { px: 26, wt: 500, fam: 'mono', color: PAL.dim, track: 4, ...o });
/** a word-landed fade is not allowed in this style: text arrives with a short rise (0.16 s) */
const rise = (t, t0) => ({ a: seg(t, t0, t0 + 0.12), dy: (1 - eo(seg(t, t0, t0 + 0.16))) * 14 });
/** number from glyph noise: digits lock right to left, the leftmost on the spoken word (one frame early) */
function num(g, s, x, y, t, land, o = {}) {
  const n = [...s].length, step = o.step ?? 0.035;
  const locks = [...s].map((_, i) => land - F - step * i);
  E.scramble(g, s, x, y, t, locks, { px: 160, wt: 600, align: 'center', tracking: -0.045, fps: 30, start: land - 0.5, ...o });
}
/** UI expand: element grows from a thin line at its centre, back-eased (0.22 s) */
function expand(g, t, t0, cx, cy, d = 0.22) {
  const p = clamp((t - t0) / d); if (p <= 0) return false;
  g.translate(cx, cy); g.scale(lerp(0.7, 1, back(p, 1.3)), lerp(0.03, 1, eo(p))); g.translate(-cx, -cy); return true;
}
function crtOff(g, t, t0, cx, cy) {   // designed disappearance: squash to a line, then to a point
  const a = seg(t, t0, t0 + 0.12), b = seg(t, t0 + 0.12, t0 + 0.2);
  if (b >= 1) return false;
  g.translate(cx, cy); g.scale(lerp(1, 0.02, ei(b)), lerp(1, 0.03, ei(a))); g.translate(-cx, -cy); return true;
}
function fitImg(g, im, cx, cy, mw, mh, alpha = 1) {
  const s = Math.min(mw / im.width, mh / im.height), w = im.width * s, h = im.height * s;
  g.save(); g.globalAlpha *= alpha; g.drawImage(im, cx - w / 2, cy - h / 2, w, h); g.restore();
}
const rrPath = (x, y, w, h, r) => { const p = new Path2D(); p.roundRect(x, y, w, h, r); return p; };

// ───────────────────────── props (all original, drawn in code) ─────────────────────────
/** the S10 tile, the protagonist: an accent phone slab */
function phone(g, cx, cy, w, h, o = {}) {
  const { accent = true, label = null, sub = null, ram = null, alpha = 1, glowR = 34 } = o;
  const p = rrPath(cx - w / 2, cy - h / 2, w, h, Math.min(w, h) * 0.17);
  E.litShape(g, p, { accent, glowR: accent ? glowR : 0, alpha, bbox: [cx - w / 2, cy - h / 2, w, h] });
  g.save(); g.globalAlpha *= alpha;
  const ink = accent ? INK : PAL.text;
  g.fillStyle = accent ? 'rgba(20,20,22,.5)' : 'rgba(255,255,255,.18)';
  g.beginPath(); g.arc(cx, cy - h / 2 + h * 0.075, Math.max(1.5, w * 0.035), 0, TAU); g.fill();
  if (label && w >= 70) txt(g, label, cx, cy - h * 0.02, { px: w * 0.2, wt: 700, color: ink });
  if (sub && w >= 70) txt(g, sub, cx, cy + h * 0.16, { px: w * 0.24, wt: 600, fam: 'disp', color: ink });
  if (ram != null) {
    const bw = w * 0.66, bh = Math.max(6, h * 0.04), bx = cx - bw / 2, by = cy + h * 0.3;
    txt(g, 'RAM', cx, by - h * 0.03, { px: w * 0.085, wt: 500, fam: 'mono', color: ink, track: 2 });
    g.fillStyle = 'rgba(20,20,22,.22)'; E.rr(g, bx, by, bw, bh, bh / 2); g.fill();
    g.fillStyle = INK; E.rr(g, bx, by, bw * ram, bh, bh / 2); g.fill();
  }
  g.restore();
}
/** a games console: generic slab with a lighter side panel */
function console_(g, cx, cy, w, h, o = {}) {
  const { alpha = 1, label = null } = o;
  E.litShape(g, rrPath(cx - w / 2, cy - h / 2, w, h, w * 0.14), { alpha, bbox: [cx - w / 2, cy - h / 2, w, h] });
  g.save(); g.globalAlpha *= alpha * 0.9;
  g.fillStyle = 'rgba(255,255,255,.07)'; E.rr(g, cx - w / 2 + w * 0.08, cy - h / 2 + h * 0.06, w * 0.22, h * 0.88, w * 0.08); g.fill();
  g.fillStyle = 'rgba(255,255,255,.12)'; g.fillRect(cx + w * 0.12, cy - h * 0.36, Math.max(1, w * 0.02), h * 0.72);
  g.restore();
  if (label && w >= 70) txt(g, label, cx + w * 0.12, cy + h * 0.02, { px: w * 0.18, wt: 700, alpha });
}
/** an AI chip: body, die, pins */
function chip(g, cx, cy, s, o = {}) {
  const { alpha = 1, sweep = null, die = true } = o;
  g.save(); g.globalAlpha *= alpha;
  const pins = 9, pl = s * 0.07, pw = Math.max(1, s * 0.022);
  g.fillStyle = PAL.mute;
  for (let i = 0; i < pins; i++) {
    const u = (i + 0.5) / pins, d = -s * 0.42 + u * s * 0.84;
    g.fillRect(cx + d - pw / 2, cy - s / 2 - pl, pw, pl); g.fillRect(cx + d - pw / 2, cy + s / 2, pw, pl);
    g.fillRect(cx - s / 2 - pl, cy + d - pw / 2, pl, pw); g.fillRect(cx + s / 2, cy + d - pw / 2, pl, pw);
  }
  g.restore();
  E.litShape(g, rrPath(cx - s / 2, cy - s / 2, s, s, s * 0.06), { alpha, sweep, bbox: [cx - s / 2, cy - s / 2, s, s] });
  if (die) {
    const d = s * 0.78;
    E.panel(g, cx - d / 2, cy - d / 2, d, d, { r: s * 0.035, fill: PAL.surf, shadow: 0, alpha });
    if (s > 120) { E.grid(g, { ox: cx, oy: cy, module: d / 8, alpha: alpha * 1.6, rect: [cx - d / 2, cy - d / 2, d, d] }); }
  }
}
function laptop(g, cx, cy, w, o = {}) {
  const { alpha = 1 } = o, h = w * 0.62;
  E.litShape(g, rrPath(cx - w * 0.42, cy - h / 2, w * 0.84, h * 0.82, w * 0.05), { alpha, bbox: [cx - w / 2, cy - h / 2, w, h] });
  g.save(); g.globalAlpha *= alpha; g.fillStyle = 'rgba(255,255,255,.06)'; E.rr(g, cx - w * 0.36, cy - h / 2 + h * 0.08, w * 0.72, h * 0.62, w * 0.02); g.fill(); g.restore();
  const base = new Path2D(); base.moveTo(cx - w * 0.5, cy + h * 0.38); base.lineTo(cx + w * 0.5, cy + h * 0.38); base.lineTo(cx + w * 0.44, cy + h * 0.47); base.lineTo(cx - w * 0.44, cy + h * 0.47); base.closePath();
  E.litShape(g, base, { alpha, bbox: [cx - w / 2, cy + h * 0.38, w, h * 0.1] });
}
function car(g, cx, cy, w, o = {}) {
  const { alpha = 1 } = o, h = w * 0.42;
  const body = new Path2D();
  body.moveTo(cx - w * 0.48, cy + h * 0.1); body.lineTo(cx - w * 0.44, cy - h * 0.12); body.lineTo(cx - w * 0.22, cy - h * 0.16);
  body.lineTo(cx - w * 0.1, cy - h * 0.5); body.lineTo(cx + w * 0.2, cy - h * 0.5); body.lineTo(cx + w * 0.34, cy - h * 0.14);
  body.lineTo(cx + w * 0.48, cy - h * 0.08); body.lineTo(cx + w * 0.48, cy + h * 0.24); body.lineTo(cx - w * 0.48, cy + h * 0.24); body.closePath();
  E.litShape(g, body, { alpha, bbox: [cx - w / 2, cy - h / 2, w, h] });
  g.save(); g.globalAlpha *= alpha;
  for (const k of [-0.27, 0.27]) { g.fillStyle = '#0B0C0F'; g.beginPath(); g.arc(cx + w * k, cy + h * 0.26, w * 0.1, 0, TAU); g.fill(); g.strokeStyle = 'rgba(255,255,255,.18)'; g.lineWidth = 2; g.stroke(); }
  g.restore();
}
/** price tag: the problem colour (red), with an up arrow */
function priceTag(g, cx, cy, s, o = {}) {
  const { alpha = 1 } = o, w = 230 * s, h = 118 * s, nx = cx - w / 2;
  const p = new Path2D();
  p.moveTo(nx + h * 0.42, cy - h / 2); p.lineTo(nx + w - 14 * s, cy - h / 2); p.quadraticCurveTo(nx + w, cy - h / 2, nx + w, cy - h / 2 + 14 * s);
  p.lineTo(nx + w, cy + h / 2 - 14 * s); p.quadraticCurveTo(nx + w, cy + h / 2, nx + w - 14 * s, cy + h / 2); p.lineTo(nx + h * 0.42, cy + h / 2);
  p.lineTo(nx, cy); p.closePath();
  g.save(); g.globalAlpha *= alpha;
  g.fillStyle = E.rgba(PAL.red, 0.14); g.fill(p); g.lineWidth = 5 * s; g.strokeStyle = PAL.red; g.shadowColor = E.rgba(PAL.red, 0.6); g.shadowBlur = 18 * s; g.stroke(p); g.shadowColor = 'transparent';
  g.beginPath(); g.arc(nx + h * 0.42, cy, 9 * s, 0, TAU); g.stroke();
  txt(g, '$', cx + 6 * s, cy + 28 * s, { px: 80 * s, wt: 700, fam: 'disp', color: PAL.red });
  const ax = cx + 72 * s; g.fillStyle = PAL.red; g.beginPath(); g.moveTo(ax, cy - 30 * s); g.lineTo(ax + 24 * s, cy + 8 * s); g.lineTo(ax - 24 * s, cy + 8 * s); g.closePath(); g.fill();
  g.fillRect(ax - 8 * s, cy + 8 * s, 16 * s, 24 * s);
  g.restore();
}
function ring(g, cx, cy, r, frac, o = {}) {
  const { width = 52, alpha = 1, color = PAL.text, track = PAL.surf3 } = o;
  g.save(); g.globalAlpha *= alpha; g.lineCap = 'butt';
  g.lineWidth = width; g.strokeStyle = track; g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.stroke();
  if (frac > 0) {
    g.strokeStyle = color; g.shadowColor = E.rgba('#FFFFFF', 0.25); g.shadowBlur = 24;
    g.beginPath(); g.arc(cx, cy, r, -Math.PI / 2, -Math.PI / 2 + TAU * frac); g.stroke();
  }
  g.restore();
}

// ───────────────────────── the rack (L04a, L04b, L05) ─────────────────────────
const RACK = { cols: 8, rows: 9, tile: 50, gap: 9, cx: 540, cy: 700 };
RACK.w = RACK.cols * RACK.tile + (RACK.cols - 1) * RACK.gap; RACK.h = RACK.rows * RACK.tile + (RACK.rows - 1) * RACK.gap;
RACK.x0 = RACK.cx - RACK.w / 2; RACK.y0 = RACK.cy - RACK.h / 2;
const SLOTS = E.snapGrid(RACK.cols, RACK.rows, RACK.tile, RACK.gap, RACK.x0, RACK.y0);
const HERO = SLOTS[4 * RACK.cols + 3];                       // the chip from L03 lands here
function cabinet(g, o = {}) {
  const m = 38; E.panel(g, RACK.x0 - m, RACK.y0 - m, RACK.w + m * 2, RACK.h + m * 2, { r: 22, ...o });
}
function rackTiles(g, shown = () => 1) {
  SLOTS.forEach((s, k) => {
    const a = shown(k); if (a <= 0) return;
    g.save(); g.translate(s.x, s.y); g.scale(a, a); chip(g, 0, 0, RACK.tile, { die: true }); g.restore();
  });
}
function memoryRing(g, p, alpha = 1) {   // high-speed memory: a lit band around the cabinet, drawn clockwise
  if (p <= 0) return;
  const m = 58, x = RACK.x0 - m, y = RACK.y0 - m, w = RACK.w + m * 2, h = RACK.h + m * 2, r = 30;
  const L = 2 * (w + h);
  g.save(); g.globalAlpha *= alpha; g.lineWidth = 10; g.strokeStyle = PAL.text; g.shadowColor = 'rgba(232,234,240,.55)'; g.shadowBlur = 22;
  g.setLineDash([L * p, L]); E.rr(g, x, y, w, h, r); g.stroke(); g.restore();
}

// ───────────────────────── scenes ─────────────────────────
export const SCENES = {

  // L01 "Memory used to be a fifth of the parts cost. Now it's over half."
  L01(g, t, b) {
    stage(g);
    const tF = wt(b, 'fifth'), tNow = wt(b, 'now'), tOver = wt(b, 'over');
    const p = eo(seg(t, 0, 0.24));                  // the panel grows out of the Device care memory bar
    const py = lerp(715, 400, p), ph = lerp(40, 560, p);
    E.panel(g, 60, py, 960, ph, { r: 28 });
    const a = seg(t, 0.14, 0.3);
    txt(g, "Memory's share of a budget", CX, 500, { px: 46, wt: 600, alpha: a });
    txt(g, "phone's parts cost", CX, 558, { px: 46, wt: 600, alpha: a });
    const bx = 120, bw = 840, by = 800, bh = 34;
    g.save(); g.globalAlpha = a;
    g.fillStyle = PAL.surf3; E.rr(g, bx, by, bw, bh, bh / 2); g.fill();
    const f1 = 0.20 * eo(seg(t, tF - 0.45, tF));
    const f2 = t < tNow ? 0 : lerp(0, 0.34, back(seg(t, tNow, tOver), 1.3));
    g.fillStyle = PAL.text; E.rr(g, bx, by, bw * f1, bh, bh / 2); g.fill();
    if (f2 > 0) { g.fillStyle = PAL.accent; g.shadowColor = E.rgba(PAL.accent, 0.6); g.shadowBlur = 18; E.rr(g, bx + bw * 0.2 - bh / 2, by, bw * f2 + bh / 2, bh, bh / 2); g.fill(); }
    g.restore();
    if (t < tNow) num(g, '20%', CX, 735, t, tF, { px: 170 });
    else num(g, '54%', CX, 735, t, tOver, { px: 170, color: PAL.accent });
    mono(g, 'Counterpoint', CX, 905, { px: 24, color: PAL.mute, alpha: a });
    finish(g);
  },

  // L02 "A PS5 has 16."
  L02(g, t, b) {
    stage(g);
    const tP = wt(b, 'ps5'), t16 = wt(b, '16');
    g.save(); if (expand(g, t, 0, 330, 600)) phone(g, 330, 600, 190, 330, { label: 'S10' }); g.restore();
    const d = seg(t, tP - F, tP + 0.22);
    if (d > 0) console_(g, 750, 600 - 300 * (1 - back(d, 1.3)), 200, 330, { label: 'PS5' });
    num(g, '8GB', 330, 900, t, 0.12, { px: 110, color: PAL.accent });
    num(g, '16GB', 750, 900, t, t16, { px: 110 });
    finish(g);
  },

  // L03 "One AI chip carries 288GB. That's 18 PS5s. On one chip."
  L03(g, t, b) {
    stage(g);
    const tChip = wt(b, 'chip'), t288 = wt(b, '288gb'), t18 = wt(b, '18'), tOne = wt(b, 'one', 1);
    const s = 560, cx = 540, cy = 660;
    const pop = back(seg(t, 0, 0.26), 1.3);
    if (pop > 0) {
      g.save(); g.translate(cx, cy); g.scale(pop, pop); g.translate(-cx, -cy);
      chip(g, cx, cy, s, { sweep: t > tOne ? seg(t, tOne, tOne + 0.9) : null });
      g.restore();
    }
    mono(g, 'AI chip · HBM3E', CX, 330, { alpha: seg(t, tChip, tChip + 0.12) });
    // 288GB on the die; on "18" it moves up and the 18 consoles fly in below it
    const m = eio(seg(t, t18 - 0.12, t18 + 0.18));
    num(g, '288GB', CX, lerp(715, 495, m), t, t288, { px: lerp(150, 92, m), color: PAL.accent });
    const cols = 6, tw = 58, th = 92, gp = 14, gx = CX - (cols * tw + (cols - 1) * gp) / 2, gy = 540;
    for (let i = 0; i < 18; i++) {
      const c = i % cols, r = Math.floor(i / cols);
      const to = { x: gx + c * (tw + gp) + tw / 2, y: gy + r * (th + gp) + th / 2, rot: 0 };
      const from = { x: CX + (i - 8.5) * 36, y: 1180, rot: (hash(i) - 0.5) * 1.2 };
      const t0 = t18 - F + i * 0.022, p = seg(t, t0, t0 + 0.3); if (p <= 0) continue;
      const q = E.flyPose(from, to, p);
      g.save(); g.translate(q.x, q.y); g.rotate(q.rot);
      E.panel(g, -tw / 2, -th / 2, tw, th, { r: 10, fill: PAL.surf2, cheap: true });
      g.fillStyle = 'rgba(255,255,255,.14)'; g.fillRect(tw * 0.08, -th * 0.34, 2, th * 0.68);
      g.restore();
    }
    const r = rise(t, t18 + 0.35);
    txt(g, '= 18 × PS5', CX, 1010 + r.dy, { px: 56, wt: 600, alpha: r.a });
    finish(g);
  },

  // L04a "And they come in racks. 72 chips per cabinet,"
  L04a(g, t, b) {
    const tRacks = wt(b, 'racks'), t72 = wt(b, '72');
    const e = eio(seg(t, 0.05, 1.35));
    const zoom = Math.exp(lerp(Math.log(560 / RACK.tile), 0, e));     // pull-back keyed in log space
    const fx = lerp(HERO.x, RACK.cx, e), fy = lerp(HERO.y, RACK.cy, e);
    const sx = lerp(540, RACK.cx, e), sy = lerp(660, RACK.cy, e);       // the chip starts where L03 left it
    E.bg(g);
    E.grid(g, { ox: sx + (0 - fx) * zoom, oy: sy + (0 - fy) * zoom, scale: zoom });
    g.save(); g.translate(sx, sy); g.scale(zoom, zoom); g.translate(-fx, -fy);
    cabinet(g, { alpha: seg(t, 0.5, 0.9) });
    const order = SLOTS.map((_, k) => k).filter(k => k !== SLOTS.indexOf(HERO));
    rackTiles(g, k => {
      if (SLOTS[k] === HERO) return 1;
      const i = order.indexOf(k), t0 = lerp(tRacks - 0.15, t72 - 0.2, 1 - Math.pow(1 - i / (order.length - 1), 1.8));
      return back(seg(t, t0, t0 + 0.18), 1.3);
    });
    g.restore();
    num(g, '72', CX, 320, t, t72, { px: 120 });
    const r = rise(t, t72 + 0.1);
    mono(g, 'chips · one rack', CX, 372 + r.dy, { alpha: r.a });
    finish(g);
  },

  // L04b "plus 17 terabytes of high-speed memory to feed them."
  L04b(g, t, b) {
    stage(g);
    const t17 = wt(b, '17'), tHS = wt(b, 'highspeed');
    cabinet(g); rackTiles(g);
    memoryRing(g, eio(seg(t, 0.05, t17 + 0.6)));
    num(g, '+17TB', CX, 320, t, t17, { px: 120, start: -1 });
    const r = rise(t, tHS - F);
    mono(g, 'high-speed memory', CX, 372 + r.dy, { alpha: r.a });
    finish(g);
  },

  // L05 "The AI memory these racks use is sold out for all of 2026."
  L05(g, t, b) {
    const tSold = wt(b, 'sold'), t2026 = wt(b, '2026');
    const z = lerp(1, 1.06, eio(seg(t, 0, tSold)));        // freeze: nothing moves but a slow push-in
    stage(g);
    g.save(); g.translate(CX, 700); g.scale(z, z); g.translate(-CX, -700);
    cabinet(g); rackTiles(g); memoryRing(g, 1);
    g.restore();
    txt(g, '+17TB', CX, 320, { px: 120, wt: 600, fam: 'disp' });
    mono(g, 'high-speed memory', CX, 372);
    const d = t - (tSold - F);
    if (d >= 0) {
      g.fillStyle = `rgba(6,7,9,${0.55 * clamp(d / 0.1)})`; g.fillRect(0, 230, W, 850);
      const s = d < 0.1 ? lerp(1.8, 1, ei(d / 0.1)) : 1, sq = d >= 0.1 && d < 0.167 ? 0.92 : 1;
      g.save(); g.translate(CX, 620); g.rotate(-0.12); g.scale(s, s * sq);
      g.lineWidth = 12; g.strokeStyle = PAL.red; g.shadowColor = E.rgba(PAL.red, 0.55); g.shadowBlur = 26;
      E.rr(g, -340, -110, 680, 220, 26); g.stroke(); g.shadowColor = 'transparent';
      txt(g, 'SOLD OUT', 0, 48, { px: 132, wt: 700, fam: 'disp', color: PAL.red, track: -2 });
      g.restore();
    }
    num(g, '2026', CX, 880, t, t2026, { px: 120 });
    const r = rise(t, t2026 + 0.2);
    mono(g, 'AI memory (HBM) · all three suppliers', CX, 950 + r.dy, { alpha: r.a });
    finish(g);
  },

  // L06 "Guess how many S10s' worth of memory one rack eats. Closest guess gets pinned."
  L06(g, t, b) {
    stage(g);
    const tS10 = wt(b, 's10s'), tEats = wt(b, 'eats'), tPin = wt(b, 'pinned');
    const px = 110, py = 560, pw = 860, ph = 240;
    g.save(); if (expand(g, t, 0, CX, py + ph / 2)) {
      E.panel(g, px, py, pw, ph, { r: 26 });
      g.fillStyle = PAL.surf3; g.beginPath(); g.arc(px + 72, py + 84, 34, 0, TAU); g.fill();
      mono(g, 'your guess', px + 130, py + 94, { align: 'left', px: 24 });
      g.fillStyle = 'rgba(255,255,255,.07)'; g.fillRect(px + 130, py + 186, pw - 200, 2);
      const typed = '? S10s', n = clamp(Math.floor((t - tS10) / 0.05) + 1, 0, typed.length);
      const shown = typed.slice(0, n);
      g.font = E.font(64, 600, 'disp');
      const tw = g.measureText(shown).width;
      if (n > 0) {
        const pulse = 1 + 0.06 * Math.max(0, Math.sin((t - tS10) * 7)) * (t < tPin ? 1 : 0);
        g.save(); g.translate(px + 130, py + 170); g.scale(pulse, pulse);
        txt(g, shown, 0, 0, { px: 64, wt: 600, fam: 'disp', align: 'left' }); g.restore();
      }
      if (t < tPin) E.caret(g, px + 130 + tw + 14, py + 148, 62, { on: (Math.floor(t * 2) % 2 === 0 || (t > tS10 && t < tS10 + 0.4)) ? 1 : 0 });
    }
    g.restore();
    // countdown ring above the box: 3, 2, 1 between "eats" and "pinned"
    const c0 = tEats, c1 = tPin - 0.25, span = (c1 - c0) / 3;
    if (t >= c0 - 0.2 && t < c1 + 0.2) {
      const out = seg(t, c1, c1 + 0.2), sIn = back(seg(t, c0 - 0.2, c0), 1.3), sc = sIn * (1 - ei(out));
      g.save(); g.translate(CX, 380); g.scale(sc, sc);
      ring(g, 0, 0, 95, clamp(1 - (t - c0) / (c1 - c0)), { width: 12, color: PAL.text });
      const k = clamp(Math.floor((t - c0) / span), 0, 2);
      const dk = t - (c0 + k * span), dy = dk < 0.2 ? -16 * Math.exp(-dk * 18) : 0;
      txt(g, String(3 - k), 0, 38 + dy, { px: 108, wt: 600, fam: 'disp' });
      g.restore();
    }
    // the pin lands on "pinned"
    const dp = seg(t, tPin - F, tPin + 0.22);
    if (dp > 0) {
      const y = lerp(450, py, back(dp, 1.4)), x = px + pw - 30;
      E.litShape(g, rrPath(x - 46, y - 46, 92, 92, 22), { accent: true, bbox: [x - 46, y - 46, 92, 92] });
      g.fillStyle = INK; g.beginPath(); g.arc(x, y - 12, 15, 0, TAU); g.fill(); g.fillRect(x - 3, y - 2, 6, 30);
      const r = rise(t, tPin + 0.1);
      mono(g, 'pinned', x, py + ph + 56 + r.dy, { color: PAL.text, alpha: r.a, align: 'center' });
    }
    finish(g);
  },

  // L07a "AI memory needs about three times the silicon for the same space."
  L07a(g, t, b) {
    stage(g);
    const tAbout = wt(b, 'about'), tThree = wt(b, 'three'), tTimes = wt(b, 'times'), tSil = wt(b, 'silicon');
    const wafer = (cx, cy, t0) => {
      const p = back(seg(t, t0, t0 + 0.24), 1.3); if (p <= 0) return false;
      g.save(); g.translate(cx, cy); g.scale(p, p);
      const r = 205, gr = g.createRadialGradient(-60, -70, 20, 0, 0, r);
      gr.addColorStop(0, '#2A2C34'); gr.addColorStop(1, PAL.surf);
      g.fillStyle = gr; g.beginPath(); g.arc(0, 0, r, 0, TAU); g.fill();
      g.save(); g.beginPath(); g.arc(0, 0, r - 6, 0, TAU); g.clip(); E.grid(g, { ox: 0, oy: 0, module: 34, major: 100, alpha: 2.4, rect: [-r, -r, r * 2, r * 2] }); g.restore();
      g.strokeStyle = 'rgba(255,255,255,.16)'; g.lineWidth = 2; g.beginPath(); g.arc(0, 0, r, 0, TAU); g.stroke();
      g.fillStyle = PAL.bg0; g.beginPath(); g.arc(0, r, 9, Math.PI, 0); g.fill();
      g.restore(); return true;
    };
    const block = (x, y, t0, col) => {   // one "same capacity" block of 4 x 2 dies
      const p = back(seg(t, t0 - F, t0 + 0.16), 1.3); if (p <= 0) return;
      g.save(); g.translate(x, y); g.scale(p, p);
      g.fillStyle = col; g.shadowColor = E.rgba('#FFFFFF', 0.4); g.shadowBlur = 16; g.fillRect(-68, -34, 136, 68);
      g.restore();
    };
    wafer(290, 660, 0); wafer(790, 660, 0.08);
    block(290 - 34 + 34, 660 - 17 + 17, tThree - 0.35, 'rgba(232,234,240,.92)');
    block(790, 660 - 80, tThree, 'rgba(232,234,240,.92)');
    block(790, 660, tThree + 0.13, 'rgba(232,234,240,.92)');
    block(790, 660 + 80, tTimes, 'rgba(232,234,240,.92)');
    const ra = rise(t, tAbout - F);
    mono(g, 'about', CX, 255 + ra.dy, { alpha: ra.a, color: PAL.text });
    num(g, '3×', CX, 405, t, tThree, { px: 150, color: PAL.accent });
    mono(g, 'regular RAM', 290, 925, { alpha: seg(t, 0.1, 0.25) });
    mono(g, 'AI memory', 790, 925, { alpha: seg(t, 0.18, 0.33) });
    const r = rise(t, tSil - F);
    mono(g, 'silicon for the same capacity', CX, 1000 + r.dy, { alpha: r.a, color: PAL.text });
    finish(g);
  },

  // L07b "So one rack eats the memory of almost 10,000 S10s." Signature: your phone becomes a field.
  L07b(g, t, b) {
    stage(g);
    const tAlmost = wt(b, 'almost'), t10k = wt(b, '10000');
    const COLS = 96, ROWS = 100, P = 7, hc = 48, hr = 80;          // 9,600 phones ("almost 10,000")
    const fieldC = { x: 540, y: 680 };
    const world = (c, r) => ({ x: fieldC.x + (c - (COLS - 1) / 2) * P, y: fieldC.y + (r - (ROWS - 1) / 2) * P });
    const hero = world(hc, hr);
    const e = eio(seg(t, 0.35, 2.3));
    const zoom = Math.exp(lerp(Math.log(300 / P), 0, e));
    const fx = lerp(hero.x, fieldC.x, e), fy = lerp(hero.y, fieldC.y, e);
    const ax = lerp(540, fieldC.x, e), ay = lerp(660, fieldC.y, e);
    const count = Math.round(Math.exp(lerp(0, Math.log(COLS * ROWS), eo(seg(t, 0.45, 2.1)))));   // faster and faster: the screen is always full
    const scr = (x, y) => [ax + (x - fx) * zoom, ay + (y - fy) * zoom];
    const pitch = P * zoom, tw = pitch * 0.62, th = pitch * 0.86;
    // spawn order: by distance from your phone, generated by rule
    const R = Math.sqrt(count / Math.PI) + 1;
    const dim = 1 - 0.35 * seg(t, t10k - 0.7, t10k - 0.4);
    g.save(); g.beginPath(); g.rect(0, 230, W, 830); g.clip();     // never into the caption band
    for (let r = Math.max(0, Math.floor(hr - R)); r <= Math.min(ROWS - 1, Math.ceil(hr + R)); r++) {
      for (let c = Math.max(0, Math.floor(hc - R)); c <= Math.min(COLS - 1, Math.ceil(hc + R)); c++) {
        const d2 = (c - hc) ** 2 + (r - hr) ** 2;
        if (d2 > count / Math.PI) continue;
        if (c === hc && r === hr) continue;
        const w = world(c, r), [x, y] = scr(w.x, w.y);
        if (x < -pitch || x > W + pitch || y < -pitch || y > H + pitch) continue;
        if (pitch > 40) phone(g, x, y, tw, th, { accent: false, alpha: dim });
        else { g.fillStyle = `rgba(170,176,192,${0.75 * dim})`; g.fillRect(x - tw / 2, y - th / 2, Math.max(1, tw), Math.max(1, th)); }
      }
    }
    g.restore();
    const [hx, hy] = scr(hero.x, hero.y);
    if (pitch > 40) phone(g, hx, hy, tw, th, { label: pitch > 160 ? 'S10' : null, sub: pitch > 160 ? '8GB' : null });
    else { E.glow(g, hx, hy, 26, PAL.accent, 0.6); g.fillStyle = PAL.accent; g.fillRect(hx - 3, hy - 4, 6, 8); }
    // the counter, on a plate over the dimmed field (your phone stays visible below it)
    const pa = seg(t, t10k - 0.6, t10k - 0.45);
    if (pa > 0) {
      g.save(); g.globalAlpha = pa; E.panel(g, 150, 420, 780, 290, { r: 28, fill: 'rgba(16,17,20,.92)' }); g.restore();
      const ra = rise(t, tAlmost - F);
      mono(g, 'almost', CX, 480 + ra.dy, { alpha: ra.a, color: PAL.text });
      num(g, '10,000', CX, 620, t, t10k, { px: 150 });
      const r = rise(t, t10k + 0.25);
      mono(g, 'S10s · one rack', CX, 680 + r.dy, { alpha: r.a });
    }
    finish(g);
  },

  // L08 "Who makes it? Mostly three companies. Samsung, SK Hynix, Micron."
  L08(g, t, b) {
    stage(g);
    const tWho = wt(b, 'who'), tThree = wt(b, 'three'), tSam = wt(b, 'samsung'), tSK = wt(b, 'sk'), tMic = wt(b, 'micron');
    const ys = [420, 620, 820], lands = [tSam, tSK, tMic], logos = ['samsung', 'skhynix', 'micron'];
    const sa = seg(t, tWho, tWho + 0.12);
    ys.forEach((y, i) => {
      g.save(); g.globalAlpha = sa; g.setLineDash([6, 8]); g.strokeStyle = 'rgba(255,255,255,.14)'; g.lineWidth = 1.5;
      E.rr(g, 130.5, y + 0.5, 820, 170, 24); g.stroke(); g.restore();
      g.save();
      if (expand(g, t, lands[i] - F, CX, y + 85)) {
        E.panel(g, 130, y, 820, 170, { r: 24 });
        fitImg(g, IMG[logos[i]], CX, y + 85, i === 1 ? 300 : 520, i === 1 ? 128 : 92);
      }
      g.restore();
    });
    const r = rise(t, tThree - F);
    txt(g, 'Mostly three companies', CX, 340 + r.dy, { px: 54, wt: 600, alpha: r.a });
    finish(g);
  },

  // L09a "Microsoft's budget went up 25 billion because of chip prices."
  L09a(g, t, b) { buyer(g, t, b, { logo: 'microsoft', big: '+$25B', land: wt(b, '25'), lines: ['2026 capex', 'rising component costs'], src: 'The Register' }); },
  // L09b "Meta added 10 billion, blaming memory in particular."
  L09b(g, t, b) { buyer(g, t, b, { logo: 'meta', big: '+$10B', land: wt(b, '10'), lines: ['more capex', 'blamed on memory pricing'], src: 'Gizmodo' }); },
  // L09c "And OpenAI lined up deals that could need up to 40% of the world's RAM."
  L09c(g, t, b) { buyer(g, t, b, { logo: 'openai', upto: wt(b, 'up', 1), big: '40%', land: wt(b, '40%'), lines: ['of world DRAM output'], badge: 'Letters of intent', src: "Reuters via Tom's Hardware" }); },

  // L10a "Up to 70% of this year's memory is expected to land in data centres."
  L10a(g, t, b) {
    stage(g);
    const tUp = wt(b, 'up'), t70 = wt(b, '70%'), tData = wt(b, 'data');
    const s = back(seg(t, 0, 0.24), 1.3);
    g.save(); g.translate(CX, 640); g.scale(s, s);
    ring(g, 0, 0, 250, 0.7 * back(seg(t, 0.2, t70), 1.2));
    g.restore();
    const ra = rise(t, tUp);
    mono(g, 'up to', CX, 585 + ra.dy, { alpha: ra.a, color: PAL.text });
    num(g, '70%', CX, 705, t, t70, { px: 140 });
    const r = rise(t, tData - F);
    txt(g, 'Data centres', CX, 990 + r.dy, { px: 58, wt: 600, alpha: r.a });
    mono(g, "WSJ via Tom's Hardware", CX, 1045, { px: 22, color: PAL.mute, alpha: seg(t, 0.2, 0.35) });
    finish(g);
  },

  // L10b "Your phone, laptop, PS5, even your car fight over the rest."
  L10b(g, t, b) {
    stage(g);
    const times = [wt(b, 'phone'), wt(b, 'laptop'), wt(b, 'ps5'), wt(b, 'car')], tFight = wt(b, 'fight');
    // the 70 % ring moves up and out of the way; the rest is what the gadgets get (no figure: "the rest")
    const e = eio(seg(t, 0, 0.4)), z = lerp(1, 0.42, e);
    g.save(); g.translate(CX, lerp(640, 335, e)); g.scale(z, z);
    ring(g, 0, 0, 250, 0.7, { width: lerp(52, 64, e) });
    g.restore();
    g.save(); if (expand(g, t, 0.18, CX, 710)) {
      E.panel(g, 110, 490, 860, 440, { r: 28 });
      mono(g, 'the rest', 150, 550, { align: 'left' });
    }
    g.restore();
    const xs = [250, 430, 640, 830], A = 6 * seg(t, tFight - 0.2, tFight + 0.6);
    times.forEach((t0, i) => {
      const p = seg(t, t0 - F, t0 + 0.22); if (p <= 0) return;
      const jx = Math.sin(t * 41 + i * 2.1) * A, jy = Math.cos(t * 37 + i * 1.3) * A * 0.6, rot = Math.sin(t * 29 + i) * A * 0.006;
      const x = xs[i] + jx, y = lerp(420, 750, back(p, 1.3)) + jy;
      g.save(); g.translate(x, y); g.rotate(rot);
      if (i === 0) phone(g, 0, 0, 128, 220, { label: 'S10' });
      else if (i === 1) laptop(g, 0, 10, 220);
      else if (i === 2) console_(g, 0, 0, 120, 210, { label: 'PS5' });
      else car(g, 0, 20, 230);
      g.restore();
    });
    finish(g);
  },

  // L11 "So budget phones get pricier, or quietly ship with less RAM."
  L11(g, t, b) {
    stage(g);
    const tPricier = wt(b, 'pricier'), tLess = wt(b, 'less');
    const s = back(seg(t, 0, 0.24), 1.3);
    const ram = lerp(1, 0.55, back(seg(t, tLess - F, tLess + 0.35), 1.2));
    g.save(); g.translate(CX, 720); g.scale(s, s); g.translate(-CX, -720);
    phone(g, CX, 720, 260, 450, { label: 'S10', ram, glowR: 44 });
    g.restore();
    const tp = seg(t, tPricier - 0.3, tPricier - F), up = back(seg(t, tPricier - F, tPricier + 0.3), 1.4);
    if (tp > 0) priceTag(g, CX, lerp(430, 360, up), lerp(0.6, 1, back(tp, 1.3)));
    finish(g);
  },

  // L12 "You can ignore AI. Its supply chain is not ignoring you." Put-away: one tile left, yours.
  L12(g, t, b) {
    stage(g);
    const tNot = wt(b, 'not');
    const off = [0.3, 0.72, 1.14, 1.56, 1.98];
    const items = [
      [300, 470, () => chip(g, 300, 470, 150)],
      [780, 470, () => { ring(g, 780, 470, 82, 0.7, { width: 22 }); }],
      [300, 900, () => console_(g, 300, 900, 110, 190)],
      [780, 900, () => priceTag(g, 780, 900, 0.75)],
      [540, 300, () => mono(g, 'sold out · 2026', 540, 310, { color: PAL.red })],
    ];
    items.forEach(([x, y, draw], i) => { g.save(); if (crtOff(g, t, off[i], x, y)) draw(); g.restore(); });
    const lit = seg(t, tNot - F, tNot + 0.1), sc = 1 + 0.1 * back(seg(t, tNot - F, tNot + 0.35), 1.6) - 0.1 * seg(t, tNot + 0.35, tNot + 0.6);
    g.save(); g.translate(CX, 690); g.scale(sc, sc); g.translate(-CX, -690);
    if (lit <= 0) phone(g, CX, 690, 170, 296, { accent: false, label: 'S10' });
    else { phone(g, CX, 690, 170, 296, { label: 'S10', glowR: 30 + 40 * lit }); E.glow(g, CX, 690, 300, PAL.accent, 0.12 * lit); }
    g.restore();
    finish(g);
  },
};

// the three buyer cards share one layout (L09a, b, c): one company per screen
function buyer(g, t, b, o) {
  stage(g);
  g.save(); if (expand(g, t, 0, CX, 680)) {
    E.panel(g, 90, 360, 900, 640, { r: 30 });
    fitImg(g, IMG[o.logo], CX, 470, 520, 104);
  }
  g.restore();
  if (o.upto != null) { const r = rise(t, o.upto - F); mono(g, 'up to', CX, 610 + r.dy, { alpha: r.a, color: PAL.text, px: 30 }); }
  num(g, o.big, CX, 750, t, o.land, { px: 180 });
  o.lines.forEach((l, i) => { const r = rise(t, o.land + 0.15 + i * 0.12); mono(g, l, CX, 830 + i * 46 + r.dy, { alpha: r.a, color: PAL.text }); });
  if (o.badge) {
    const r = rise(t, o.land + 0.3);
    g.save(); g.globalAlpha = r.a; g.font = E.font(30, 600); const w = g.measureText(o.badge.toUpperCase()).width + 60;
    g.strokeStyle = 'rgba(232,234,240,.7)'; g.lineWidth = 2; E.rr(g, CX - w / 2, 880 + r.dy, w, 54, 27); g.stroke(); g.restore();
    txt(g, o.badge.toUpperCase(), CX, 918 + r.dy, { px: 30, wt: 600, alpha: r.a });
  }
  mono(g, o.src, CX, 975, { px: 22, color: PAL.mute, alpha: seg(t, 0.2, 0.35) });
  finish(g);
}
