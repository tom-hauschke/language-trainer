const assert = require("assert");
const fs = require("fs");
const vm = require("vm");

const code = fs.readFileSync("static/app.js", "utf8");
const context = {};
vm.createContext(context);
vm.runInContext(code.slice(code.indexOf("function normalizeText"), code.indexOf("function makeElement")), context);

const translation = {
  text: "arbeiten",
  part_of_speech: "verb",
  alternatives: [
    { text: "arbeiten", part_of_speech: "verb" },
    { text: "Arbeit", part_of_speech: "noun" },
  ],
};

assert.deepStrictEqual(context.translationForPartOfSpeech(translation, "verb").accepted, ["arbeiten"]);
assert.deepStrictEqual(context.translationForPartOfSpeech(translation, "noun").accepted, ["Arbeit"]);
assert.strictEqual(context.translationForPartOfSpeech(translation, "adjective"), null);
console.log("Quiz answers are filtered by word type");
