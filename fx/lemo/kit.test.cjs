// node --test fx/lemo/kit.test.cjs
const test = require("node:test");
const assert = require("node:assert");
const KIT = require("./kit.js");

test("stepAt gives null before the first step", () => {
  assert.strictEqual(KIT.stepAt([[1, "+0"], [2, "+5"]], 0.5), null);
});

test("stepAt gives the step at its exact time", () => {
  assert.strictEqual(KIT.stepAt([[1, "+0"], [2, "+5"]], 2), "+5");
});

test("stepAt holds the earlier step between two", () => {
  assert.strictEqual(KIT.stepAt([[1, "+0"], [2, "+5"], [3, "+9"]], 2.5), "+5");
});

test("stepAt holds the last step after it", () => {
  assert.strictEqual(KIT.stepAt([[1, "+0"], [2, "+5"]], 9), "+5");
});

test("colour falls back with no tag and throws on an unknown one", () => {
  const pal = { micron: "#4da3ff" };
  assert.equal(KIT.colour(pal, null, "#ff4a2e"), "#ff4a2e");
  assert.equal(KIT.colour(pal, "micron", "#ff4a2e"), "#4da3ff");
  assert.throws(() => KIT.colour(pal, "nvidia", "#ff4a2e"), /micron/);
});

test("tagColourAt gives the span colour inside and the fallback outside", () => {
  const spans = [{ start: 1, end: 2, color: "#4da3ff" }];
  assert.equal(KIT.tagColourAt(spans, 1.5, "#eceae4"), "#4da3ff");
  assert.equal(KIT.tagColourAt(spans, 2.5, "#eceae4"), "#eceae4");
});

test("lerpAt is 0 outside, 1 on the hold and linear on a ramp", () => {
  const keys = [[2, 0], [2.3, 1], [4.7, 1], [5, 0]];
  assert.equal(KIT.lerpAt(keys, 1), 0);
  assert.equal(KIT.lerpAt(keys, 3), 1);
  assert.ok(Math.abs(KIT.lerpAt(keys, 2.15) - 0.5) < 1e-9);
  assert.equal(KIT.lerpAt(keys, 6), 0);
  assert.equal(KIT.lerpAt([], 3), 0);
});

test("bezierAt starts on the first point and ends on the last", () => {
  const c = [[315, 1226], [195, 1366], [298, 1356], [238, 1536]];
  assert.deepEqual(KIT.bezierAt(c, 0), [315, 1226]);
  assert.deepEqual(KIT.bezierAt(c, 1), [238, 1536]);
});

test("easeOutBack starts at 0, ends at 1 and overshoots on the way", () => {
  assert.ok(Math.abs(KIT.easeOutBack(0)) < 1e-9);
  assert.ok(Math.abs(KIT.easeOutBack(1) - 1) < 1e-9);
  assert.ok(KIT.easeOutBack(0.7) > 1);
});

test("loopAt looks the ring's state up by time", () => {
  const ev = { timeline: [{ t: 3, state: "opening" }, { t: 3.4, state: "spinning" }, { t: 10, state: "closing" },
                          { t: 10.4, state: "closed" }, { t: 11, state: "gone" }] };
  assert.deepEqual(KIT.loopAt(ev, 1), { state: "hidden", since: 0 });
  const mid = KIT.loopAt(ev, 5);
  assert.equal(mid.state, "spinning");
  assert.ok(Math.abs(mid.since - 1.6) < 1e-9);
  assert.equal(KIT.loopAt(ev, 10.6).state, "closed");
});
