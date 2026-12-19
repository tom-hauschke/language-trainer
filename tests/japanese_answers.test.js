const assert = require("assert");
const fs = require("fs");
const vm = require("vm");

const code = fs.readFileSync("static/app.js", "utf8");
const context = {};
vm.createContext(context);
vm.runInContext(code.slice(code.indexOf("function normalizeText"), code.indexOf("function makeElement")), context);

const expected = {
  text: "家",
  reading: "いえ",
  romaji: "Ie",
  alternatives: [
    { text: "家", reading: "いえ", romaji: "Ie" },
    { text: "建物", reading: "たてもの", romaji: "Tatemono" },
  ],
};

for (const answer of ["家", "いえ", "Ie", "建物", "たてもの", "Tatemono"]) {
  assert.strictEqual(context.matchesJapanese(answer, expected), true, answer);
}
assert.strictEqual(context.matchesJapanese("wrong", expected), false);
console.log("Multiple Japanese meanings accept all writings");
