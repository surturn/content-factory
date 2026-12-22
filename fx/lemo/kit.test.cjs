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
