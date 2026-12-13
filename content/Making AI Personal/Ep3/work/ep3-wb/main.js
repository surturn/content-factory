// Ep3 whiteboard: one board, one clock (reel time). ?part=1&beat=L03 renders that beat's window.
const Q = new URLSearchParams(location.search);
const part = Q.get('part') || '1', id = Q.get('beat') || 'L03';
const beats = await (await fetch(`beats/part${part}.json`)).json();
const beat = beats.find(b => b.beat === id);
if (!beat) throw new Error(`no beat ${id}`);
if (beat.dur >= 6) throw new Error(`beat ${id} is ${beat.dur}s: inserts must stay under 6 s`);
const { build } = await import(part === '1' ? './film.js' : `./film${part}.js`);   // one board file per part
const { board, cam, ev } = await build(beats);
const ctx = document.getElementById('c').getContext('2d');
window.DUR = beat.dur;
window.EV = ev;                                         // reel-time sound events (events.mjs → events.json)
window.render = t => board.render(ctx, beat.tl_start + t, cam);
window.READY = true;
