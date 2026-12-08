// Ep3 motion graphics: one page, one beat per render (?part=1&beat=L03).
// Beat lengths and word times come from beats/part<N>.json (written by tools/assemble.py --plan),
// so every land happens on the spoken word in Sydney's voiceover.
import * as E from './engine.js';
import { SCENES, setup } from './scenes.js';

const cv = document.getElementById('c'), g = cv.getContext('2d');
await Promise.all([400, 500, 600, 700, 800].flatMap(w => [`${w} 40px Inter`, `${w} 40px InterTight`, `${w} 40px JBMono`]).map(f => document.fonts.load(f)));
const Q = new URLSearchParams(location.search);
const part = Q.get('part') || '1', id = Q.get('beat') || 'L03';
const beats = await (await fetch(`beats/part${part}.json`)).json();
const beat = beats.find(b => b.beat === id);
if (!beat) throw new Error(`no beat ${id} in beats/part${part}.json`);
if (beat.dur >= 6) throw new Error(`beat ${id} is ${beat.dur}s: inserts must stay under 6 s`);
const scene = SCENES[id];
if (!scene) throw new Error(`no scene for ${id}`);
await setup();
window.DUR = beat.dur;
window.render = t => { g.setTransform(1, 0, 0, 1, 0, 0); scene(g, t, beat); };
window.READY = true;
