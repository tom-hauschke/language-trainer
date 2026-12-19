const assert = require("assert");
const scheduler = require("../static/spaced-repetition.js");

const entries = [
  { id: "book", translations: { en: "book", de: "Buch", es: "libro", ja: "本" } },
  { id: "house", translations: { en: "house", de: "Haus", es: "casa", ja: "家" } },
];
const now = 1000000;
let progress = {};

assert.strictEqual(scheduler.dueEntries(entries, progress, now).length, 2);
scheduler.review(progress, "book", true, now);
assert.strictEqual(scheduler.get(progress, "book").box, 1);
assert.deepStrictEqual(scheduler.dueEntries(entries, progress, now).map(entry => entry.id), ["house"]);
assert.strictEqual(scheduler.dueEntries(entries, progress, now + 86400000).some(entry => entry.id === "book"), true);
scheduler.review(progress, "book", false, now + 86400000);
assert.strictEqual(scheduler.get(progress, "book").box, 0);
assert.strictEqual(scheduler.get(progress, "book").due > now + 86400000, true);
console.log("Spaced repetition is shared by the four-language entry");
