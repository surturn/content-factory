// film.js: Ep3 Part 1 as one continuous whiteboard story (Whiteboard Explainer).
// Board time T = reel time (seconds). Every draw call ends on a spoken word (beats/part1.json),
// and each insert is a window [tl_start, tl_start + dur] of this one timeline.
// Figures come only from the Ep3 fact sheet.
import * as W from './engine/wb.js';
import { clamp, lerp } from '/core/lib.js';

const SW = 1080, SH = 1920, FOCUS_Y = 650;          // content sits around screen y 650 (focal zone 240..1060)
W.setScreen(SW, SH);
const BLACK = '#23262c', YEL = '#F5B800', RED = '#c8413a';

/** the keyed camera plus a slow handheld drift and a small punch-in on every key number */
class LiveCam extends W.Camera {
  constructor(keys, punches) { super(keys); this.p = punches; }
  at(t) {
    const c = super.at(t);
    let k = 0; for (const tp of this.p) { const d = t - tp; if (d > 0 && d < 1.2) k += (1 - Math.exp(-d / .05)) * Math.exp(-d / .32); }
    const z = c.z * (1 + .045 * k);
    return { x: c.x + 6 * Math.sin(.83 * t) / z, y: c.y + 5 * Math.sin(.61 * t + 1.3) / z, z, r: c.r + .004 * Math.sin(.47 * t + .4) };
  }
}

const IMG = {};
async function loadLogos() {
  const names = ['samsung', 'skhynix', 'micron', 'microsoft', 'meta', 'openai'];
  await Promise.all(names.map(n => new Promise((ok, no) => {
    const im = new Image(); im.onload = () => { IMG[n] = im; ok(); }; im.onerror = () => no(new Error('logo ' + n)); im.src = `assets/logos/${n}_on-dark.png`;
  })));
}

export async function build(beats) {
  await W.loadFont('tech', 'fonts/EMSTech.json');
  await loadLogos();
  // ── spoken words on the reel clock
  const words = [];
  for (const b of beats) for (const w of b.words) words.push({ line: b.line, w: w.w, T: b.tl_start + w.t });
  words.sort((a, b) => a.T - b.T);
  const norm = s => s.toLowerCase().replace(/[^a-z0-9%]/g, '');
  const at = (line, word, n = 0) => {
    const k = norm(word); let c = 0, last = -1;
    for (const x of words) if (x.line === line && norm(x.w) === k) { if (Math.abs(x.T - last) < 0.01) continue; last = x.T; if (c++ === n) return x.T; }
    throw new Error(`no word "${word}" #${n} in ${line}`);
  };

  const tl = new W.Timeline();
  const K = new W.Pen('k', BLACK, { park: [1320, 560], len: 250 });
  const K2 = new W.Pen('k2', BLACK, { park: [1320, 860], len: 250 });
  const Y = new W.Pen('y', YEL, { park: [1320, 380], len: 250 });
  const R = new W.Pen('r', RED, { park: [1320, 300], len: 250 });
  const draw = (pen, shapes, t0, by, o = {}) => tl.draw(pen, shapes, t0, { by, ...o });
  const txt = (s, x, y, h, o = {}) => W.text(s, x, y, { h, ...o });
  const box = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
  const yhatch = (x, y, w, h, o = {}) => W.hatch(box(x + 6, y + 6, w - 12, h - 12), { spacing: 15, w: 9, alpha: .62, color: YEL, ...o });
  const khatch = (x, y, w, h, o = {}) => W.hatch(box(x + 4, y + 4, w - 8, h - 8), { spacing: 14, w: 6, alpha: .7, color: BLACK, ...o });
  const phone = (x, y, w, h, o = {}) => [W.roundRect(x, y, w, h, Math.min(w, h) * .16, { w: o.w ?? 9 }), W.line(x + w * .38, y + h * .07, x + w * .62, y + h * .07, { w: Math.max(4, (o.w ?? 9) * .6) })];
  const objs = [], magnets = [];

  // ── A · L01 + L02: your phone, a PS5, memory's share of a cheap phone's parts cost
  const tFifth = at('L01', 'fifth'), tCost = at('L01', 'cost'), tNow = at('L01', 'now'), tOver = at('L01', 'over');
  const tHalf = at('L01', 'half');
  const CLR = .3;                                   // key numbers finish this long before their word: the pen is already lifting away
  draw(K, phone(180, 300, 150, 270), 15.0, 15.3);
  draw(K2, W.rect(120, 830, 840, 60), 15.02, 15.24);
  draw(K2, khatch(120, 830, 168, 60), 15.26, 15.5);
  draw(Y, yhatch(180, 300, 150, 270), 15.34, 15.7);
  draw(K, txt('20%', 190, 985, 80, { align: 'center' }), 15.32, tFifth - CLR);
  draw(K2, txt('S10', 255, 640, 40, { align: 'center' }), 15.52, 15.7);
  draw(K, txt('8GB', 255, 712, 50, { align: 'center' }), 15.62, 15.88);
  draw(K2, txt('memory / parts cost', 120, 800, 34), 15.97, tCost);
  draw(K2, txt('Counterpoint', 960, 1040, 28, { align: 'right' }), tCost + .05, tCost + .45);
  draw(K2, khatch(288, 830, 286, 60), tNow, tOver - .1);
  draw(K, txt('54%', 600, 985, 80, { align: 'center' }), tNow - .05, tHalf - CLR);
  draw(K2, W.circle(600, 955, 82, { w: 7, lap: .5 }), tHalf + .25, tHalf + .55);
  const tPS5 = at('L02', 'ps5'), t16 = at('L02', '16');
  draw(K, [W.rect(750, 300, 150, 270), W.line(790, 322, 790, 548, { w: 6 })], tPS5 - .42, tPS5 - .05);
  draw(K2, txt('PS5', 825, 640, 40, { align: 'center' }), tPS5 + .02, tPS5 + .3);
  draw(K, txt('16GB', 825, 722, 66, { align: 'center' }), tPS5, t16 - CLR);

  // ── B · L03: one AI chip, 288GB, 18 PS5s
  const t288 = at('L03', '288gb'), t18 = at('L03', '18'), tPS5s = at('L03', 'ps5s'), tChip2 = at('L03', 'chip', 1);
  draw(K, W.arrow(985, 640, 790, 1420, { curve: [1110, 1050], w: 8, head: 30 }), 20.13, 20.75);
  draw(K2, txt('AI chip', 540, 1395, 42, { align: 'center' }), 20.2, 20.7);
  draw(K, W.rect(270, 1430, 540, 420), 20.77, 21.02);
  const pins = [];
  for (let i = 0; i < 5; i++) {
    const d = 330 + i * 105, yy = 1480 + i * 80;
    pins.push(W.line(d, 1430, d, 1398, { w: 6 }), W.line(d, 1850, d, 1882, { w: 6 }), W.line(270, yy, 238, yy, { w: 6 }), W.line(810, yy, 842, yy, { w: 6 }));
  }
  draw(K, pins, t288 + .1, t288 + .95);
  draw(K2, txt('288GB', 540, 1700, 132, { align: 'center', w: 15 }), 20.55, t288 - CLR);
  const minis = [];
  for (let i = 0; i < 18; i++) { const c = i % 6, r = Math.floor(i / 6); minis.push(W.roundRect(290 + c * 56, 1905 + r * 76, 44, 64, 8, { w: 5 })); }
  draw(K, minis, t18 - .25, tPS5s + .15);
  draw(K2, txt('= 18 × PS5', 640, 2030, 54), t18, tPS5s + .35);
  draw(K, W.line(330, 1740, 750, 1740, { w: 8 }), tChip2 - .1, tChip2 + .2);

  // ── C · L04a, L04b, L05: the rack, 72 chips, +17TB, SOLD OUT 2026
  const tRacks = at('L04', 'racks'), t72 = at('L04', '72'), tChips = at('L04', 'chips'), t17 = at('L04', '17'), tHS = at('L04', 'highspeed'), tMem = at('L04', 'memory');
  draw(K, W.arrow(850, 1630, 1400, 1630, { w: 8, head: 30 }), 25.15, 25.6);
  draw(K2, txt('× 72', 1125, 1595, 50, { align: 'center' }), 25.55, 25.95);
  draw(K, W.rect(1480, 1420, 440, 620), 25.65, tRacks + .05);
  const gl = [];
  for (let i = 1; i < 8; i++) gl.push(W.line(1480 + i * 55, 1432, 1480 + i * 55, 2028, { w: 5, jitter: .6 }));
  for (let j = 1; j < 9; j++) gl.push(W.line(1492, 1420 + j * 68.9, 1908, 1420 + j * 68.9, { w: 5, jitter: .6 }));
  draw(K, gl, tRacks + .08, t72);
  const s72 = txt('72', 1560, 1385, 78);
  draw(K2, s72, t72 - .62, t72 - CLR);
  draw(K2, txt('chips', s72.x0 + s72.width + 26, 1385, 52), t72 + .15, tChips + .3);
  const wave = []; for (let y = 1430; y <= 2030; y += 12) wave.push([1968 + Math.sin(y / 34) * 14, y]);
  draw(K, W.curve(wave, { w: 9 }), t17 - .1, t17 + .6);
  draw(K2, txt('+17TB', 1975, 1665, 74), t17 - .62, t17 - CLR);
  draw(K2, txt('high-speed', 2005, 1730, 36), tHS - .1, tHS + .35);
  draw(K2, txt('memory', 2005, 1780, 36), tHS + .37, tMem + .3);
  const tSold = at('L05', 'sold'), t2026 = at('L05', '2026');
  draw(R, W.rect(1440, 1600, 520, 200, { w: 12 }), tSold - .62, tSold - .25);
  draw(R, txt('SOLD OUT', 1700, 1748, 96, { align: 'center', w: 13 }), tSold - .23, tSold + .2);
  draw(R, txt('2026', 1700, 1915, 76, { align: 'center', w: 12 }), tSold + .25, t2026 - CLR);

  // ── E · L06: how many S10s? a guess, pinned
  const tS10s = at('L06', 's10s'), tEats = at('L06', 'eats'), tClosest = at('L06', 'closest'), tGuess2 = at('L06', 'guess', 1), tPinned = at('L06', 'pinned');
  draw(K, W.arrow(1700, 2085, 1700, 2440, { w: 8, head: 30 }), 36.08, 36.55);
  draw(K2, txt('how many S10s?', 1700, 2530, 52, { align: 'center' }), 36.25, tS10s + .1);
  draw(K2, txt('?', 1700, 2800, 220, { align: 'center', w: 22 }), tEats - .9, tEats - CLR);
  draw(K, phone(1880, 2610, 70, 125, { w: 6 }), 37.6, 38.1);
  draw(Y, yhatch(1880, 2610, 70, 125, { spacing: 12, w: 7 }), 38.12, 38.4);
  draw(K, W.roundRect(1300, 2880, 800, 180, 30), tClosest - .05, tClosest + .4);
  draw(K2, txt('your guess:', 1340, 2990, 42), tClosest + .4, tGuess2);
  draw(K, W.line(1640, 3000, 2000, 3000, { w: 5 }), tGuess2 + .02, tGuess2 + .3);
  const pinAt = { x: 2070, y: 2895 };
  magnets.push({ t: tPinned, size: 'pin' });
  objs.push({ draw: (ctx, t, c) => { if (t < tPinned - .35) return; const lift = 1 - clamp((t - (tPinned - .35)) / .35); W.drawPinMagnet(ctx, pinAt.x, pinAt.y, c, { size: 120, lift: lift * lift, color: YEL }); } });

  // ── F · L07a: two wafers, about 3x the silicon for the same capacity
  const tAbout = at('L07', 'about'), tThree = at('L07', 'three'), tTimes = at('L07', 'times'), tSilicon = at('L07', 'silicon');
  draw(K, W.circle(300, 2800, 200, { w: 8 }), 41.82, 42.3);
  draw(K2, W.circle(800, 2800, 200, { w: 8 }), 41.86, 42.34);
  draw(K2, txt('regular RAM', 300, 3070, 34, { align: 'center' }), 42.4, 42.85);
  draw(K, txt('AI memory', 800, 3070, 34, { align: 'center' }), 42.35, 42.8);
  draw(K, khatch(240, 2770, 120, 60), 42.85, tAbout);
  draw(K, [khatch(740, 2700, 120, 60), khatch(740, 2770, 120, 60), khatch(740, 2840, 120, 60)], tAbout + .04, tTimes);
  draw(K2, txt('about 3× the silicon', 540, 2540, 58, { align: 'center' }), tThree - .35, tSilicon + .1);

  // ── G · L07b: one rack eats almost 10,000 S10s
  const tOne = at('L07', 'one'), tAlmost = at('L07', 'almost'), t10k = at('L07', '10000'), tS10 = at('L07', 's10s');
  const cells = [];
  for (let r = 0; r < 6; r++) for (let c = 0; c < 10; c++) cells.push({ c, r, x: 268 + c * 56, y: 3660 + r * 80 });
  const hero = cells.find(q => q.c === 4 && q.r === 2);
  cells.sort((a, b) => Math.hypot(a.c - 4, (a.r - 2) * 1.4) - Math.hypot(b.c - 4, (b.r - 2) * 1.4));
  draw(K, phone(hero.x, hero.y, 40, 64, { w: 5 }), 45.75, 45.98);
  draw(Y, yhatch(hero.x - 2, hero.y - 2, 44, 68, { spacing: 9, w: 6 }), 45.98, 46.2);
  const rest = cells.filter(q => q !== hero);
  draw(K, rest.filter((_, i) => i % 2 === 0).flatMap(q => phone(q.x, q.y, 40, 64, { w: 5 })), 46.05, 47.28, { minGap: .01 });
  draw(K2, txt('1 rack eats', 540, 3600, 48, { align: 'center' }), tOne - .05, 46.83);
  draw(K2, rest.filter((_, i) => i % 2 === 1).flatMap(q => phone(q.x, q.y, 40, 64, { w: 5 })), 46.85, 47.7, { minGap: .01 });
  draw(K, txt('almost 10,000', 540, 4240, 90, { align: 'center', w: 12 }), tAlmost - .45, t10k - CLR);
  draw(K2, txt('S10s', 540, 4310, 52, { align: 'center' }), t10k + .35, tS10 + .25);
  draw(K2, W.line(230, 4258, 850, 4258, { w: 8 }), tS10 + .3, tS10 + .6);

  // ── H · L08: who makes it? three magnet cards
  const tWho = at('L08', 'who'), tMostly = at('L08', 'mostly'), tComp = at('L08', 'companies');
  const lands8 = [at('L08', 'samsung'), at('L08', 'sk'), at('L08', 'micron')];
  draw(K, W.arrow(840, 3900, 1330, 3900, { w: 8, head: 30, curve: [1090, 3820] }), 48.95, 49.45);
  draw(K, txt('Who makes it?', 1700, 3480, 66, { align: 'center' }), tWho, 50.25);
  draw(K2, txt('mostly 3 companies', 1700, 3565, 42, { align: 'center' }), tMostly - .05, tComp + .1);
  const card = (logo, x, y, w, h, tLand, o = {}) => (magnets.push({ t: tLand, size: 'card' }), objs.push({ draw: (ctx, t, c) => {
    if (t < tLand - .3) return;
    const lift = 1 - clamp((t - (tLand - .3)) / .3), up = lift * lift * 36;
    const [sx, sy] = W.toScreen(c, x, y), s = c.z;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.save(); ctx.filter = `blur(${(8 + lift * 16) * s}px)`; ctx.fillStyle = `rgba(40,40,50,${.32 - lift * .12})`;
    ctx.beginPath(); ctx.roundRect(sx - w * s / 2 + (6 + up * .6) * s, sy - h * s / 2 + (10 + up) * s, w * s, h * s, 16 * s); ctx.fill(); ctx.restore();
    ctx.save(); ctx.translate(sx, sy - up * s); ctx.scale(s * (1 + lift * .06), s * (1 + lift * .06)); ctx.rotate(o.rot ?? 0);
    ctx.fillStyle = '#141416'; ctx.beginPath(); ctx.roundRect(-w / 2, -h / 2, w, h, 16); ctx.fill();
    const im = IMG[logo], k = Math.min((w - 70) / im.width, (h - 34) / im.height); ctx.drawImage(im, -im.width * k / 2, -im.height * k / 2, im.width * k, im.height * k);
    const mg = ctx.createRadialGradient(-w / 2 + 22, -h / 2 + 18, 2, -w / 2 + 26, -h / 2 + 24, 18); mg.addColorStop(0, '#ffffff'); mg.addColorStop(.4, '#bfc4cc'); mg.addColorStop(1, '#6d727b');
    ctx.fillStyle = mg; ctx.beginPath(); ctx.arc(-w / 2 + 26, -h / 2 + 24, 15, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  } }));
  card('samsung', 1700, 3720, 520, 140, lands8[0], { rot: -.02 });
  card('skhynix', 1700, 3900, 520, 140, lands8[1], { rot: .015 });
  card('micron', 1700, 4080, 520, 140, lands8[2], { rot: -.01 });

  // ── I · L09a, b, c: the buyers, one row each
  const t25 = at('L09', '25'), tBecause = at('L09', 'because'), t10 = at('L09', '10'), tBlaming = at('L09', 'blaming'), tUp = at('L09', 'up', 2), t40 = at('L09', '40%'), tWorld = at('L09', 'worlds');
  draw(K, W.arrow(1700, 4170, 1700, 4560, { w: 8, head: 30 }), 54.68, 55.05);
  card('microsoft', 1370, 4700, 360, 110, at('L09', 'microsofts'));
  draw(K, txt('+$25B', 1600, 4740, 88, { w: 12 }), t25 - .8, t25 - CLR);
  draw(K2, txt('2026 capex', 1600, 4805, 32), t25 + .6, tBecause + .2);
  draw(K2, txt('The Register', 1600, 4850, 28), tBecause + .25, tBecause + .7);
  card('meta', 1370, 5000, 360, 110, at('L09', 'meta'));
  draw(K, txt('+$10B', 1600, 5040, 88, { w: 12 }), t10 - .8, t10 - CLR);
  draw(K2, txt('blamed on memory pricing', 1600, 5100, 28), tBlaming - .1, tBlaming + .9);
  draw(K2, txt('Gizmodo', 1600, 5146, 26), tBlaming + .95, tBlaming + 1.3);
  card('openai', 1370, 5300, 360, 110, at('L09', 'openai'));
  draw(K, txt('up to 40%', 1600, 5345, 80, { w: 11 }), tUp - .45, t40 - CLR);
  draw(K2, txt('of world DRAM output', 1600, 5402, 28), t40 + .4, tWorld + .25);
  draw(K2, txt('letters of intent', 1615, 5462, 30), tWorld + .3, tWorld + .7);
  draw(K, txt("Reuters via Tom's Hardware", 1600, 5520, 26), t40 + .5, tWorld + .1);
  draw(K, W.rect(1598, 5426, 300, 50, { w: 6 }), tWorld + .15, tWorld + .62);

  // ── J · L10a, L10b: up to 70% to data centres, everything else fights over the rest
  const t70 = at('L10', '70%'), tData = at('L10', 'data'), tCentres = at('L10', 'centres');
  const cx = 400, cy = 5230, rr = 230, a0 = 54 * Math.PI / 180, a1 = a0 + Math.PI * 2 * .7;   // the 30 % left over faces right
  const sector = [[cx, cy]]; for (let i = 0; i <= 40; i++) { const a = lerp(a0, a1, i / 40); sector.push([cx + Math.cos(a) * (rr - 10), cy + Math.sin(a) * (rr - 10)]); }
  draw(K, W.circle(cx, cy, rr, { w: 9 }), 66.96, 67.28);
  draw(K, [W.line(cx, cy, cx + Math.cos(a0) * rr, cy + Math.sin(a0) * rr, { w: 6 }), W.line(cx, cy, cx + Math.cos(a1) * rr, cy + Math.sin(a1) * rr, { w: 6 })], 67.29, 67.46);
  draw(K, W.hatch(sector, { spacing: 18, w: 7, alpha: .7, color: BLACK }), 67.48, t70 + .5);
  draw(K2, txt('up to 70%', cx, 4935, 92, { align: 'center', w: 12 }), 66.85, t70 - .2);
  draw(K2, txt('→ data centres', cx, 5560, 48, { align: 'center' }), tData - .5, tCentres + .1);
  const gp = { phone: at('L10', 'phone'), laptop: at('L10', 'laptop'), ps5: at('L10', 'ps5'), car: at('L10', 'car'), fight: at('L10', 'fight'), rest: at('L10', 'rest') };
  // the rest: a box too small for four gadgets
  draw(K, [W.arrow(cx + 150, cy, 750, cy, { w: 7, head: 26 }), ...W.rect(770, 5090, 270, 270, { w: 7 })], gp.phone - .9, gp.phone - .3);
  draw(K2, phone(790, 5110, 54, 92, { w: 6 }), gp.phone - .28, gp.phone);
  draw(Y, yhatch(788, 5108, 58, 96, { spacing: 10, w: 7 }), gp.phone + .02, gp.phone + .28);
  draw(K, [W.rect(880, 5118, 110, 66, { w: 6 }), W.line(866, 5194, 1004, 5194, { w: 6 })], gp.laptop - .3, gp.laptop);
  draw(K2, [W.rect(800, 5226, 52, 96, { w: 6 }), W.line(814, 5236, 814, 5312, { w: 5 })], gp.ps5 - .28, gp.ps5);
  draw(K, [W.poly([[880, 5320], [892, 5286], [920, 5280], [936, 5256], [990, 5256], [1006, 5284], [1022, 5290], [1022, 5320], [880, 5320]], { w: 6 }), W.circle(905, 5322, 11, { w: 5 }), W.circle(996, 5322, 11, { w: 5 })], gp.car - .3, gp.car);
  const fz = []; for (const [x, y] of [[862, 5104], [1012, 5230], [868, 5236], [958, 5222]]) fz.push(W.poly([[x - 13, y - 9], [x - 4, y + 7], [x + 4, y - 9], [x + 13, y + 7]], { w: 5 }));
  draw(K, fz, gp.fight, gp.fight + .4);
  draw(K2, txt('the rest', 905, 5070, 38, { align: 'center' }), gp.rest - .35, gp.rest + .1);

  // ── K · L11, L12: your phone, pricier, less RAM; ignore it; it is not ignoring you
  const tPricier = at('L11', 'pricier'), tLess = at('L11', 'less'), tRam = at('L11', 'ram'), tIgnore = at('L12', 'ignore'), tAI = at('L12', 'ai'), tNot = at('L12', 'not'), tYou = at('L12', 'you', 1);
  draw(K, W.arrow(905, 5385, 1480, 5880, { w: 8, head: 30, curve: [1250, 5520] }), 75.72, 76.05);
  draw(K, phone(1560, 5850, 280, 500, { w: 11 }), 76.06, 76.45);
  draw(Y, yhatch(1560, 5850, 280, 500, { spacing: 20, w: 12 }), 76.2, 76.9);
  draw(K2, txt('S10', 1700, 6010, 64, { align: 'center' }), 76.3, 76.62);
  draw(K, W.rect(1600, 6262, 200, 40, { w: 6 }), 76.47, 76.7);
  draw(K2, txt('RAM', 1700, 6245, 28, { align: 'center' }), 76.65, 76.95);
  draw(K, khatch(1600, 6262, 200, 40, { spacing: 10, w: 5, alpha: .85 }), 76.72, 77.05);
  const tag = W.poly([[1900, 5935], [1935, 5890], [2130, 5890], [2130, 5980], [1935, 5980], [1900, 5935]], { w: 9 });
  draw(R, [tag, W.circle(1935, 5935, 8, { w: 5 })], tPricier - .4, tPricier - .05);
  draw(R, txt('$', 2010, 5962, 66, { align: 'center', w: 10 }), tPricier - .04, tPricier + .15);
  draw(R, W.arrow(2085, 5960, 2085, 5745, { w: 10, head: 32 }), tPricier + .17, tPricier + .45);
  tl.erase(W.zigzag(1705, 6258, 95, 48, 3), tLess - .05, tRam - tLess + .35, { width: 46, strength: .92 });
  tl.erase(W.zigzag(1880, 5720, 270, 280, 4), tIgnore - .05, tAI - tIgnore + .45, { width: 120, strength: .9 });
  draw(R, W.circle(1700, 6100, 330, { w: 12, lap: .9 }), tNot - .02, tYou + .1);
  tl.end();

  // ── ghosts of old lessons (faint, never over a region's text)
  const ghosts = [
    ...W.text('RAM?', 820, 420, { h: 90, alpha: .07 }), W.circle(1900, 900, 120, { alpha: .06 }), ...W.text('GB', 1300, 2350, { h: 120, alpha: .06 }),
    W.arrow(200, 3300, 420, 3420, { alpha: .06 }), ...W.text('x = ?', 2050, 4420, { h: 80, alpha: .06 }), W.circle(250, 4650, 90, { alpha: .05 }),
    ...W.text('supply', 1100, 6450, { h: 70, alpha: .06 }), W.rect(150, 5900, 260, 160, { alpha: .05 }),
  ].flat(2).map(s => { s.color = '#9aa0a8'; return s; });
  const board = new W.Board(tl, { W: 2400, H: 7700, ghosts });
  for (const p of [K, K2, Y, R]) board.objs.push({ draw: (ctx, t, c) => W.drawMarker(ctx, p, W.penPose(p, t, cam), c, t) });
  board.objs.push({ draw: (ctx, t, c) => { for (const e of tl.erasers) W.drawEraser(ctx, e, t, c); } });
  for (const o of objs) board.objs.splice(0, 0, o);           // cards and magnets under the pens

  // ── camera: look(x, y) puts world (x, y) at screen (540, FOCUS_Y)
  const look = (t, x, y, z, e = 'io') => [t, x, y + (SH / 2 - FOCUS_Y) / z, z, 0, e];
  const punches = [tHalf, t16, t288, t72, t17, tSold, t2026, tEats, tThree, t10k, t25, t10, t40, t70, tPricier, tNot];
  const cam = new LiveCam([
    look(14.8, 540, 650, 1), look(18.3, 540, 650, 1), look(20.1, 560, 630, 1.04),
    look(20.9, 540, 1700, 1), look(25.0, 540, 1700, 1.03),
    look(26.0, 1120, 1720, .62), look(28.45, 1130, 1720, .62), look(29.0, 1720, 1720, .9),
    look(31.8, 1720, 1720, .9), look(tSold, 1740, 1720, 1.0), look(36.0, 1740, 1725, 1.0),
    look(36.7, 1700, 2790, 1), look(41.75, 1700, 2800, 1.02),
    look(42.15, 540, 2800, 1, 'o'), look(45.68, 540, 2800, 1.02),
    look(45.95, hero.x + 20, hero.y + 32, 2.6, 'o'), look(46.2, hero.x + 20, hero.y + 32, 2.6), look(48.0, 540, 3930, 1), look(49.3, 540, 3930, 1.02),
    look(49.85, 1700, 3800, 1), look(54.6, 1700, 3800, 1.03),
    look(55.1, 1720, 4740, 1), look(59.0, 1720, 4760, 1), look(59.45, 1720, 5030, 1), look(62.55, 1720, 5045, 1), look(62.95, 1720, 5320, 1), look(66.88, 1720, 5330, 1),
    look(67.3, 540, 5230, 1, 'o'), look(71.5, 540, 5240, 1), look(72.0, 600, 5225, 1.06), look(75.62, 610, 5220, 1.1),
    look(76.1, 1700, 6110, .95), look(79.9, 1720, 6080, .97), look(83.6, 1700, 6100, 1.04),
  ], punches);
  const ev = tl.ev.map(e => {
    if (e.x == null) return e;
    const [sx, sy] = W.toScreen(cam.at(e.t), e.x, e.y);
    return { ...e, sx: Math.round(sx), sy: Math.round(sy) };
  });
  for (const m of magnets) ev.push({ t: +m.t.toFixed(3), type: 'magnet', size: m.size });
  ev.sort((a, b) => a.t - b.t);
  return { tl, board, cam, ev };
}
