// film3.js: Ep3 Part 3 as one continuous whiteboard (Whiteboard Explainer), same rules as film.js.
// Board time T = reel time. Every draw ends on a spoken word (beats/part3.json); each insert is a
// window [tl_start, tl_start + dur]. Figures only from the Ep3 fact sheet (Part 3 section).
// Times come from the words, never fixed numbers, so the board follows any recut of the reel.
import * as W from './engine/wb.js';
import { clamp } from '/core/lib.js';

const SW = 1080, SH = 1920, FOCUS_Y = 650;
W.setScreen(SW, SH);
const BLACK = '#23262c', YEL = '#F5B800', RED = '#c8413a';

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
const loadLogo = n => new Promise((ok, no) => { const im = new Image(); im.onload = () => { IMG[n] = im; ok(); }; im.onerror = () => no(new Error('logo ' + n)); im.src = `assets/logos/${n}_on-dark.png`; });

export async function build(beats) {
  await W.loadFont('tech', 'fonts/EMSTech.json');
  await loadLogo('micron');
  const words = [];
  for (const b of beats) for (const w of b.words) words.push({ line: b.line, w: w.w, T: b.tl_start + w.t });
  words.sort((a, b) => a.T - b.T);
  const norm = s => s.toLowerCase().replace(/[^a-z0-9%]/g, '');
  const at = (line, word, n = 0) => {
    const k = norm(word); let c = 0, last = -1;
    for (const x of words) if (x.line === line && norm(x.w) === k) { if (Math.abs(x.T - last) < 0.01) continue; last = x.T; if (c++ === n) return x.T; }
    throw new Error(`no word "${word}" #${n} in ${line}`);
  };
  const T0 = line => Math.min(...beats.filter(b => b.line === line).map(b => b.tl_start));
  const T1 = line => Math.max(...beats.filter(b => b.line === line).map(b => b.tl_start + b.dur));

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
  const CLR = .3;                                   // key numbers finish this long before their word

  // ── A · L01: the phone spec sheet, RAM row by tier (TrendForce)
  const a0 = T0('L01');
  const tFirst = at('L01', 'first'), tTF = at('L01', 'trendforce'), tTop = at('L01', 'topend'), t12 = at('L01', '12gb');
  const tFewer = at('L01', 'fewer'), t16 = at('L01', '16gb'), tModels = at('L01', 'models');
  const tMid = at('L01', 'midrange'), t8 = at('L01', '8gb'), tEntry = at('L01', 'entrylevel'), t4 = at('L01', '4gb');
  draw(K, txt('phone RAM', 540, 340, 70, { align: 'center' }), a0 + .05, tFirst + .2);
  draw(K2, W.rect(110, 390, 860, 590), a0 + .1, a0 + .75);
  draw(K2, [W.line(130, 630, 950, 630, { w: 4 }), W.line(130, 810, 950, 810, { w: 4 })], a0 + .8, a0 + 1.15);
  draw(K2, txt('TrendForce', 960, 1030, 28, { align: 'right' }), tTF - .1, tTF + .4);
  draw(K, txt('top-end', 150, 560, 50), tTop - .4, tTop + .15);
  draw(K2, txt('12GB', 930, 575, 88, { align: 'right', w: 12 }), tTop + .05, t12 - CLR);
  draw(K, txt('16GB', 505, 562, 46, { align: 'center' }), tFewer - .3, t16 - .05);
  draw(R, W.line(438, 545, 574, 527, { w: 9 }), t16 + .05, tModels + .1);
  draw(K, txt('mid-range', 150, 745, 50), tMid - .4, tMid + .2);
  draw(K2, txt('8GB', 930, 760, 88, { align: 'right', w: 12 }), tMid + .1, t8 - CLR);
  draw(K, txt('entry', 150, 925, 50), tEntry - .35, tEntry + .1);
  draw(K2, txt('4GB', 930, 940, 88, { align: 'right', w: 12 }), tEntry + .15, t4 - CLR);

  // ── B · L02: same phone, a price tag, +13% (Gartner forecast)
  const b0 = T0('L02');
  const tGartner = at('L02', 'gartner'), tPrices = at('L02', 'prices'), tAbout = at('L02', 'about'), t13 = at('L02', '13%');
  const tAbove = at('L02', 'above'), tYear2 = at('L02', 'year', 1), tSame = at('L02', 'same'), tSpec = at('L02', 'spec');
  const tHigher = at('L02', 'higher'), tPrice = at('L02', 'price');
  draw(K, W.arrow(540, 1070, 540, 1420, { w: 8, head: 30 }), b0 - .45, b0 + .1);
  draw(K, phone(170, 1480, 240, 420), tGartner, tPrices);
  draw(K2, txt('Gartner forecast', 900, 1835, 28, { align: 'right' }), tGartner + .05, tGartner + .6);
  const tag = W.poly([[470, 1640], [520, 1570], [900, 1570], [900, 1710], [520, 1710], [470, 1640]], { w: 9 });
  draw(R, [tag, W.circle(522, 1640, 9, { w: 5 })], tPrices + .05, tAbout - .1);
  draw(R, txt('+13%', 715, 1685, 100, { align: 'center', w: 12 }), tAbout - .15, t13 + .1);
  draw(K2, txt('vs last year', 715, 1775, 36, { align: 'center' }), tAbove - .05, tYear2 + .3);
  draw(K, txt('same spec', 290, 1985, 48, { align: 'center' }), tSame - .1, tSpec + .2);
  draw(R, txt('higher price', 715, 1985, 48, { align: 'center' }), tHigher - .1, tPrice + .2);
  draw(R, W.arrow(950, 1720, 950, 1530, { w: 9, head: 28 }), tPrice + .22, tPrice + .5);

  // ── C · L03: laptops, +15 to 20%, HP's memory share 15% to 35%, PCs +17%
  const tLaptops = at('L03', 'laptops'), tDell = at('L03', 'dell'), tLenovo = at('L03', 'lenovo'), tHP = at('L03', 'hp');
  const t15 = at('L03', '15'), t20 = at('L03', '20%'), tHikes = at('L03', 'hikes'), tHPs = at('L03', 'hps'), tCFO = at('L03', 'cfo');
  const tMemory = at('L03', 'memory'), tFrom = at('L03', 'from'), t15b = at('L03', '15%'), tCost = at('L03', 'cost'), tTo2 = at('L03', 'to', 1), t35 = at('L03', '35%');
  const tGartner3 = at('L03', 'gartner'), tPrices3 = at('L03', 'prices'), tUp3 = at('L03', 'up'), t17 = at('L03', '17%');
  draw(K, W.arrow(985, 1640, 1290, 1640, { w: 8, head: 30, curve: [1140, 1560] }), tLaptops - .6, tLaptops - .1);
  draw(K, [W.roundRect(1360, 1430, 680, 420, 24), W.line(1290, 1885, 2110, 1885), W.line(1360, 1850, 1290, 1885), W.line(2040, 1850, 2110, 1885)], tLaptops - .05, tDell - .05);
  draw(K2, txt('laptops', 1700, 1395, 56, { align: 'center' }), tLaptops - .05, tLaptops + .45);
  draw(K2, txt('Dell', 1480, 1545, 54, { align: 'center' }), tDell - .2, tDell + .25);
  draw(K, txt('Lenovo', 1700, 1545, 54, { align: 'center' }), tLenovo - .2, tLenovo + .3);
  draw(K2, txt('HP', 1920, 1545, 54, { align: 'center' }), tHP - .1, tHP + .2);
  draw(R, txt('+15 to 20%', 1700, 1705, 92, { align: 'center', w: 12 }), t15 - .45, t20 - CLR + .1);
  draw(K, txt('warned hikes', 1700, 1790, 38, { align: 'center' }), tHikes - .15, tHikes + .35);
  draw(K2, txt('PCWorld', 2030, 1830, 26, { align: 'right' }), tHikes + .4, tHikes + .75);
  draw(K2, txt("HP's CFO", 1300, 2010, 46), tHPs - .1, tCFO + .2);
  draw(K, txt('memory share of PC build cost', 1300, 2065, 34), tMemory - .1, tCost + .15);
  draw(K2, W.rect(1300, 2100, 800, 90), tCFO + .25, tFrom - .02);
  draw(K2, khatch(1300, 2100, 120, 90), tFrom, t15b - .05);
  draw(K2, txt('15%', 1360, 2265, 60, { align: 'center' }), t15b - .02, t15b + .4);
  draw(K, khatch(1420, 2100, 160, 90), tTo2 - .1, t35 - .05);
  draw(R, txt('35%', 1580, 2265, 76, { align: 'center', w: 11 }), tTo2 - .2, t35 + .1);
  draw(K, txt('Ars Technica', 2100, 2225, 26, { align: 'right' }), t35 + .2, t35 + .6);
  draw(K2, txt('Gartner forecast: PC prices', 1700, 2360, 38, { align: 'center' }), tGartner3 - .05, tPrices3 + .2);
  draw(R, txt('+17%', 1700, 2480, 100, { align: 'center', w: 12 }), tUp3 - .3, t17 - CLR + .1);

  // ── D · L04: consoles up, then no new Nvidia gaming GPU (reportedly)
  const d0 = T0('L04');
  const tGaming = at('L04', 'gaming'), tSony = at('L04', 'sony'), tPS5 = at('L04', 'ps5'), t100 = at('L04', '100'), tMarch = at('L04', 'march');
  const tNintendo = at('L04', 'nintendo'), tToo = at('L04', 'too'), tNvidia = at('L04', 'nvidia'), tRep = at('L04', 'reportedly'), tPlanned = at('L04', 'planned');
  const tNo = at('L04', 'no'), tNew = at('L04', 'new'), tGPU = at('L04', 'gpu'), tFirstD = at('L04', 'first'), tYears = at('L04', 'years');
  draw(K2, W.arrow(1290, 2500, 900, 2650, { w: 8, head: 30, curve: [1120, 2620] }), d0 - .5, d0 + .05);
  draw(K, txt('gaming', 540, 2625, 72, { align: 'center' }), tGaming - .1, tGaming + .45);
  draw(K2, [W.rect(150, 2690, 150, 270), W.line(190, 2712, 190, 2938, { w: 6 })], tSony - .1, tPS5 - .05);
  draw(K, txt('PS5', 225, 3010, 40, { align: 'center' }), tPS5 - .05, tPS5 + .3);
  draw(R, txt('+$100', 610, 2860, 104, { align: 'center', w: 12 }), tPS5, t100 + .1);
  draw(K2, txt('March 2026', 610, 2935, 38, { align: 'center' }), tMarch - .1, tMarch + .45);
  draw(K, txt('Nintendo, Microsoft: up too', 540, 3065, 42, { align: 'center' }), tNintendo - .1, tToo);
  draw(K2, txt('Nvidia (reportedly)', 540, 3175, 46, { align: 'center' }), tNvidia - .1, tRep + .45);
  draw(K, [W.rect(180, 3215, 720, 230), W.circle(370, 3330, 80, { w: 7 }), W.circle(710, 3330, 80, { w: 7 }), W.line(260, 3445, 260, 3475, { w: 6 }), W.line(820, 3445, 820, 3475, { w: 6 })], tNvidia, tPlanned + .1);
  draw(R, [W.line(200, 3225, 880, 3435, { w: 12 }), W.line(880, 3225, 200, 3435, { w: 12 })], tNo - .1, tNew + .1);
  draw(R, txt('no new gaming GPU', 540, 3540, 54, { align: 'center' }), tNew + .15, tGPU + .35);
  draw(K2, txt('a first in about 30 years', 540, 3610, 44, { align: 'center' }), tFirstD - .2, tYears + .25);

  // ── E · L05: PS6 slips along a timeline (reportedly)
  const e0 = T0('L05');
  const tSonyE = at('L05', 'sony'), tRepE = at('L05', 'reportedly'), tWeighing = at('L05', 'weighing'), tPS6 = at('L05', 'ps6');
  const tDelay = at('L05', 'delay'), t2028 = at('L05', '2028'), t2029 = at('L05', '2029');
  draw(K, W.arrow(925, 3330, 1285, 3330, { w: 8, head: 30 }), e0 - .45, e0 + .05);
  draw(K, W.arrow(1320, 3420, 2170, 3420, { w: 7, head: 26 }), tSonyE - .05, tRepE);
  const ticks = [], years = ['2026', '2027', '2028', '2029'];
  years.forEach((y, i) => { const x = 1400 + i * 200; ticks.push(W.line(x, 3405, x, 3437, { w: 6 }), txt(y, x, 3485, 38, { align: 'center' })); });
  draw(K2, ticks, tRepE, tWeighing + .25);
  draw(K, txt('reportedly', 1700, 3565, 34, { align: 'center' }), tRepE + .05, tRepE + .5);
  draw(K, W.rect(1740, 3220, 320, 120), tPS6 - .45, tPS6 - .05);
  draw(K2, txt('PS6', 1900, 3310, 72, { align: 'center', w: 11 }), tPS6 - .05, tDelay);
  draw(R, W.line(1790, 3385, 2010, 3385, { w: 10 }), tDelay, t2028 - .05);
  draw(R, txt('?', 2120, 3330, 90, { align: 'center', w: 11 }), t2029 - .2, t2029 + .2);

  // ── F · L06: how long? two forecasts side by side
  const f0 = T0('L06');
  const tHow = at('L06', 'how'), tLong = at('L06', 'long'), tForecasts = at('L06', 'forecasts'), tDisagree = at('L06', 'disagree');
  const tMicrons = at('L06', 'microns'), tCEO = at('L06', 'ceo'), tExp = at('L06', 'expects'), t27 = at('L06', '2027'), t28 = at('L06', '2028');
  const tTighter = at('L06', 'tighter'), tYearF = at('L06', 'year'), tGartnerF = at('L06', 'gartner'), tExp2 = at('L06', 'expects', 1);
  const tRelief = at('L06', 'relief'), tLate = at('L06', 'late'), t27b = at('L06', '2027', 1), tBigger = at('L06', 'bigger'), t28b = at('L06', '2028', 1);
  draw(K2, W.arrow(1650, 3610, 1010, 3960, { w: 8, head: 30, curve: [1380, 3940] }), f0 - .5, f0 + .05);
  draw(K, txt('How long?', 540, 4005, 96, { align: 'center', w: 12 }), tHow - .05, tLong + .25);
  draw(K2, txt('forecasts disagree', 540, 4075, 44, { align: 'center' }), tForecasts - .1, tDisagree + .3);
  draw(K, W.dashed([[540, 4115], [540, 4680]], { w: 5 }), tDisagree + .3, tDisagree + .6);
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
  card('micron', 300, 4175, 380, 100, tMicrons, { rot: -.02 });
  draw(K2, txt('CEO', 300, 4270, 36, { align: 'center' }), tCEO - .1, tCEO + .3);
  draw(K, W.poly([[110, 4310], [110, 4530], [490, 4530]], { w: 6 }), tExp - .1, tExp + .25);
  draw(K2, [txt('2027', 230, 4580, 34, { align: 'center' }), txt('2028', 400, 4580, 34, { align: 'center' })], t27 - .1, t28 + .15);
  draw(R, W.curve([[130, 4500], [230, 4480], [330, 4415], [470, 4325]], { w: 9 }), t27 + .1, tTighter);
  draw(R, txt('tighter', 300, 4665, 58, { align: 'center', w: 10 }), tTighter - .05, tYearF + .2);
  draw(K2, txt('Gartner', 780, 4200, 56, { align: 'center' }), tGartnerF - .1, tGartnerF + .4);
  draw(K, W.poly([[600, 4310], [600, 4530], [980, 4530]], { w: 6 }), tExp2 - .1, tExp2 + .25);
  draw(K, W.curve([[620, 4420], [700, 4360], [780, 4350], [850, 4400], [960, 4515]], { w: 9 }), tRelief - .2, t27b);
  draw(K2, [txt('late 2027', 745, 4580, 30, { align: 'center' }), txt('2028', 945, 4580, 34, { align: 'center' })], tLate - .1, t28b);
  draw(K, txt('relief, then drops', 780, 4665, 40, { align: 'center' }), tBigger - .1, t28b + .3);

  // ── G · L08: long-term contracts lock up supply; your phone gets what's left
  const g0 = T0('L08');
  const tThis = at('L08', 'this'), tGlitch = at('L08', 'glitch'), tLongterm = at('L08', 'longterm'), tContracts = at('L08', 'contracts');
  const tBiggest = at('L08', 'biggest'), tBuyers = at('L08', 'buyers'), tLock = at('L08', 'lock'), tUp = at('L08', 'up'), tSupply = at('L08', 'supply');
  const tYearsG = at('L08', 'years'), tAhead = at('L08', 'ahead'), tEveryone = at('L08', 'everyone'), tElse = at('L08', 'else'), tPays = at('L08', 'pays'), tLeft = at('L08', 'left');
  draw(K2, W.arrow(1000, 4500, 1280, 4380, { w: 8, head: 28 }), g0 - .45, g0 + .05);
  draw(K, txt("This isn't a glitch.", 1700, 4065, 60, { align: 'center' }), tThis - .05, tGlitch + .25);
  draw(K2, txt('long-term contracts', 1700, 4135, 42, { align: 'center' }), tLongterm - .1, tContracts + .25);
  const racks = [];
  for (const x of [1320, 1430, 1540]) { racks.push(W.rect(x, 4165, 80, 115, { w: 6 })); for (let j = 1; j < 4; j++) racks.push(W.line(x + 10, 4165 + j * 28, x + 70, 4165 + j * 28, { w: 4 })); }
  draw(K, racks, tBiggest - .4, tBuyers);
  draw(K2, txt('biggest buyers', 1650, 4250, 40), tBiggest - .05, tBuyers + .3);
  draw(K, W.rect(1300, 4300, 800, 125, { w: 8 }), tBuyers + .05, tLock - .05);
  draw(K2, khatch(1300, 4300, 690, 125), tLock - .05, tAhead);
  draw(R, [W.rect(1610, 4345, 90, 75, { w: 9 }), W.arc(1655, 4345, 32, Math.PI, Math.PI * 2, { w: 9 })], tLock - .05, tUp + .25);
  draw(K, [txt('2027', 1430, 4480, 34, { align: 'center' }), txt('2028', 1700, 4480, 34, { align: 'center' }), txt('2029', 1970, 4480, 34, { align: 'center' })], tSupply - .1, tYearsG + .1);
  draw(K, W.arrow(1300, 4520, 2100, 4520, { w: 6, head: 22 }), tYearsG + .12, tAhead + .2);
  draw(K2, phone(2015, 4322, 62, 92, { w: 5 }), tAhead + .25, tEveryone);
  draw(Y, yhatch(2013, 4320, 66, 96, { spacing: 10, w: 7 }), tElse - .1, tElse + .25);
  draw(K, txt('everyone else', 1960, 4600, 40, { align: 'center' }), tEveryone - .1, tElse + .2);
  draw(R, txt("pays for what's left", 1850, 4665, 46, { align: 'center' }), tPays - .1, tLeft + .3);
  tl.end();

  const ghosts = [
    ...W.text('RAM', 1850, 700, { h: 90, alpha: .07 }), W.circle(2050, 1100, 110, { alpha: .06 }), ...W.text('$', 120, 2350, { h: 120, alpha: .06 }),
    W.arrow(1950, 2850, 2150, 2950, { alpha: .06 }), ...W.text('GB', 2000, 3900, { h: 100, alpha: .06 }), W.rect(150, 4700, 260, 140, { alpha: .05 }),
  ].flat(2).map(s => { s.color = '#9aa0a8'; return s; });
  const board = new W.Board(tl, { W: 2400, H: 6200, ghosts });
  for (const p of [K, K2, Y, R]) board.objs.push({ draw: (ctx, t, c) => W.drawMarker(ctx, p, W.penPose(p, t, cam), c, t) });
  board.objs.push({ draw: (ctx, t, c) => { for (const e of tl.erasers) W.drawEraser(ctx, e, t, c); } });
  for (const o of objs) board.objs.splice(0, 0, o);

  const look = (t, x, y, z, e = 'io') => [t, x, y + (SH / 2 - FOCUS_Y) / z, z, 0, e];
  const punches = [t12, t13, t20, t35, t17, t100, tNo, tPS6, tTighter, tLock];
  const cam = new LiveCam([
    look(a0 - .3, 540, 665, 1), look(b0 - .45, 540, 690, 1.02),
    look(b0 + .25, 540, 1735, 1), look(tLaptops - .65, 560, 1735, 1.03),
    look(tLaptops - .05, 1700, 1650, 1), look(tHPs - .45, 1700, 1660, 1.02),
    look(tHPs + .05, 1700, 2195, 1), look(d0 - .55, 1700, 2200, 1.02),
    look(d0 + .1, 540, 2820, 1), look(tNvidia - .5, 540, 2830, 1.02),
    look(tNvidia, 540, 3375, 1), look(e0 - .45, 540, 3380, 1.02),
    look(e0 + .15, 1720, 3375, 1), look(f0 - .5, 1720, 3380, 1.02),
    look(f0 + .1, 540, 4315, 1), look(g0 - .45, 540, 4325, 1.02),
    look(g0 + .1, 1700, 4355, 1), look(T1('L08') + .5, 1710, 4360, 1.05),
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
