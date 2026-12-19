const languageNames = {
  en: "English",
  de: "Deutsch",
  es: "Español",
  ja: "日本語",
};

const languageOrder = ["en", "de", "es", "ja"];
const scheduler = globalThis.SpacedRepetition;
const state = {
  entries: [],
  currentEntry: null,
  sourceLanguage: null,
  mode: "selected",
  progress: {},
  seenEntryIds: new Set(),
  practiceAhead: false,
  partOfSpeech: "",
  targetTranslations: {},
};

const elements = {
  stats: document.querySelector("#stats"),
  setupCard: document.querySelector("#setup-card"),
  quizCard: document.querySelector("#quiz-card"),
  errorCard: document.querySelector("#error-card"),
  errorMessage: document.querySelector("#error-message"),
  modeInputs: document.querySelectorAll('input[name="practice-mode"]'),
  languageSelect: document.querySelector("#language-select"),
  sourceLanguage: document.querySelector("#source-language"),
  startButton: document.querySelector("#start-button"),
  promptLanguage: document.querySelector("#prompt-language"),
  promptWord: document.querySelector("#prompt-word"),
  promptReading: document.querySelector("#prompt-reading"),
  scheduleNote: document.querySelector("#schedule-note"),
  answerForm: document.querySelector("#answer-form"),
  answerFields: document.querySelector("#answer-fields"),
  feedback: document.querySelector("#feedback"),
  nextButton: document.querySelector("#next-button"),
  sourcesDialog: document.querySelector("#sources-dialog"),
  sourcesTitle: document.querySelector("#sources-title"),
  sourcesContent: document.querySelector("#sources-content"),
  closeSources: document.querySelector("#close-sources"),
};

function normalizeText(value) {
  return String(value || "").normalize("NFKC").toLowerCase().trim().replace(/\s+/g, " ");
}

function normalizeAnswer(value) {
  return normalizeText(value).replace(/[^\p{L}\p{N}\s]/gu, "").replace(/\s+/g, " ").trim();
}

function normalizeRomaji(value) {
  return normalizeText(value)
    .replace(/[āīūēō]/g, character => ({ "ā": "a", "ī": "i", "ū": "u", "ē": "e", "ō": "o" })[character])
    .replace(/[^a-z\s]/g, "")
    .replace(/\s+/g, "");
}

function matches(answer, accepted, normalizer = normalizeAnswer) {
  const normalized = normalizer(answer);
  return Boolean(normalized) && accepted.some(candidate => normalizer(candidate) === normalized);
}

function alternativesFor(translation) {
  if (translation.alternatives?.length) return translation.alternatives;
  return [
    {
      text: translation.text,
      reading: translation.reading,
      romaji: translation.romaji,
      part_of_speech: translation.part_of_speech,
      sources: translation.sources,
    },
  ];
}

function japaneseAlternatives(expected) {
  return alternativesFor(expected);
}

function translationForPartOfSpeech(translation, partOfSpeech) {
  const alternatives = alternativesFor(translation).filter(
    alternative => !partOfSpeech || alternative.part_of_speech === partOfSpeech
  );
  if (!alternatives.length) return null;
  const primary = alternatives[0];
  return {
    ...translation,
    text: primary.text,
    reading: primary.reading,
    romaji: primary.romaji,
    accepted: alternatives.map(alternative => alternative.text),
    accepted_readings: alternatives.map(alternative => alternative.reading).filter(Boolean),
    accepted_romaji: alternatives.map(alternative => alternative.romaji).filter(Boolean),
    alternatives,
    part_of_speech: partOfSpeech || translation.part_of_speech,
  };
}

function hasCompatibleTranslations(entry, sourceLanguage) {
  const partOfSpeech = entry.translations[sourceLanguage].part_of_speech;
  if (!partOfSpeech) return true;
  return languageOrder
    .filter(language => language !== sourceLanguage)
    .every(language => translationForPartOfSpeech(entry.translations[language], partOfSpeech));
}

function japaneseCandidates(expected) {
  const alternativeWritings = japaneseAlternatives(expected).flatMap(alternative => [
    alternative.text,
    alternative.reading,
    alternative.romaji,
  ]);
  return [
    ...alternativeWritings,
    ...(expected.accepted || []),
    ...(expected.accepted_readings || []),
    ...(expected.accepted_romaji || []),
  ].filter(Boolean);
}

function matchesJapanese(answer, expected) {
  const normalizedAnswer = normalizeAnswer(answer);
  const normalizedRomajiAnswer = normalizeRomaji(answer);
  return japaneseCandidates(expected).some(candidate => {
    const textMatches = normalizedAnswer && normalizeAnswer(candidate) === normalizedAnswer;
    const romajiMatches = normalizedRomajiAnswer && normalizeRomaji(candidate) === normalizedRomajiAnswer;
    return textMatches || romajiMatches;
  });
}

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function wordButton(language, translation, className = "word-button") {
  const button = makeElement("button", className, translation.text);
  button.type = "button";
  button.addEventListener("click", () => openSources(language, translation));
  return button;
}

function openSources(language, translation) {
  elements.sourcesTitle.textContent = `${languageNames[language]}: ${translation.text}`;
  elements.sourcesContent.replaceChildren();
  if (language === "ja") {
    const writings = japaneseAlternatives(translation)
      .map(alternative => `${alternative.text} (${alternative.reading}, ${alternative.romaji})`)
      .join(" · ");
    elements.sourcesContent.append(makeElement("p", "source-reading", `Accepted writings: ${writings}`));
  } else if (translation.accepted?.length > 1) {
    elements.sourcesContent.append(
      makeElement("p", "source-reading", `Accepted answers: ${translation.accepted.join(" / ")}`)
    );
  }
  const confidence = makeElement("p", "confidence", `Confidence: ${translation.confidence || "unrated"}`);
  elements.sourcesContent.append(confidence);
  const list = makeElement("ul", "source-list");
  (translation.sources || []).forEach(source => {
    const item = document.createElement("li");
    const link = makeElement("a", "", source.label || source.name);
    link.href = source.url;
    link.target = "_blank";
    link.rel = "noreferrer";
    item.append(link);
    if (source.retrieved_at) {
      item.append(makeElement("span", "source-date", ` · ${new Date(source.retrieved_at).toLocaleDateString()}`));
    }
    list.append(item);
  });
  elements.sourcesContent.append(list);
  elements.sourcesDialog.showModal();
}

function renderStats() {
  const wordCount = state.entries.reduce((total, entry) => total + Object.keys(entry.translations).length, 0);
  const dueCount = scheduler.dueEntries(state.entries, state.progress).length;
  elements.stats.textContent = `${dueCount} due · ${state.entries.length} entries · ${wordCount} words`;
}

function currentMode() {
  return document.querySelector('input[name="practice-mode"]:checked').value;
}

function updateModeVisibility() {
  elements.languageSelect.hidden = currentMode() === "random";
}

function chooseEntry() {
  state.mode = currentMode();
  const sourceLanguage = state.mode === "random"
    ? languageOrder[Math.floor(Math.random() * languageOrder.length)]
    : elements.sourceLanguage.value;
  const now = Date.now();
  let candidates = scheduler.dueEntries(state.entries, state.progress, now)
    .filter(entry => !state.seenEntryIds.has(entry.id));
  let practiceAhead = false;
  if (!candidates.length) {
    const upcoming = state.entries
      .filter(entry => !state.seenEntryIds.has(entry.id))
      .sort((first, second) => scheduler.get(state.progress, first.id).due - scheduler.get(state.progress, second.id).due);
    if (upcoming.length) {
      candidates = upcoming;
      practiceAhead = true;
    } else {
      state.seenEntryIds.clear();
      candidates = scheduler.dueEntries(state.entries, state.progress, now);
    }
  }
  if (!candidates.length) {
    candidates = [...state.entries].sort(
      (first, second) => scheduler.get(state.progress, first.id).due - scheduler.get(state.progress, second.id).due
    );
    practiceAhead = true;
  }
  const compatibleCandidates = candidates.filter(entry => hasCompatibleTranslations(entry, sourceLanguage));
  if (compatibleCandidates.length) candidates = compatibleCandidates;
  const entry = practiceAhead
    ? candidates[0]
    : candidates[Math.floor(Math.random() * candidates.length)];
  state.partOfSpeech = entry.translations[sourceLanguage].part_of_speech || "";
  state.practiceAhead = practiceAhead;
  state.seenEntryIds.add(entry.id);
  state.currentEntry = entry;
  state.sourceLanguage = sourceLanguage;
  renderQuiz();
}

function renderQuiz() {
  const entry = state.currentEntry;
  const source = entry.translations[state.sourceLanguage];
  elements.setupCard.hidden = true;
  elements.quizCard.hidden = false;
  elements.scheduleNote.textContent = state.practiceAhead
    ? "Practice ahead — this entry is scheduled for later."
    : "Spaced repetition is shared across all four languages.";
  elements.promptLanguage.textContent = `${languageNames[state.sourceLanguage]}${state.partOfSpeech ? ` · ${state.partOfSpeech}` : ""}`;
  elements.promptWord.textContent = source.text;
  elements.promptWord.onclick = () => openSources(state.sourceLanguage, source);
  elements.promptReading.textContent = state.sourceLanguage === "ja"
    ? `Hiragana: ${source.reading} · Romaji: ${source.romaji}`
    : "";
  elements.answerFields.replaceChildren();
  elements.feedback.replaceChildren();
  elements.nextButton.hidden = true;
  elements.answerForm.querySelector("button[type=submit]").disabled = false;
  state.targetTranslations = {};
  const requestedTargets = languageOrder.filter(language => language !== state.sourceLanguage);
  requestedTargets.forEach(language => {
    const expected = translationForPartOfSpeech(entry.translations[language], state.partOfSpeech);
    if (expected) state.targetTranslations[language] = expected;
  });
  const targetLanguages = Object.keys(state.targetTranslations);
  if (!targetLanguages.length) {
    elements.feedback.textContent = "No translations with matching word types.";
    elements.nextButton.hidden = false;
    elements.answerForm.querySelector("button[type=submit]").disabled = true;
    return;
  }
  targetLanguages.forEach(language => {
    const expected = state.targetTranslations[language];
    const field = makeElement("div", "answer-field");
    const label = makeElement(
      "label",
      "",
      `Answer in ${languageNames[language]}${expected.part_of_speech ? ` (${expected.part_of_speech})` : ""}`
    );
    label.htmlFor = `answer-${language}`;
    const input = document.createElement("input");
    input.id = `answer-${language}`;
    input.name = `answer-${language}`;
    input.autocomplete = "off";
    input.required = true;
    if (language === "ja") {
      input.lang = "ja";
      input.placeholder = "Japanese, hiragana, or romaji";
      field.append(label, input, makeElement("p", "hint", "One answer is enough."));
    } else {
      field.append(label, input);
    }
    elements.answerFields.append(field);
  });
}

function checkAnswers(event) {
  event.preventDefault();
  const entry = state.currentEntry;
  const targetLanguages = Object.keys(state.targetTranslations);
  const results = [];
  targetLanguages.forEach(language => {
    const expected = state.targetTranslations[language];
    const answer = document.querySelector(`#answer-${language}`).value;
    const correct = language === "ja"
      ? matchesJapanese(answer, expected)
      : matches(answer, expected.accepted || [expected.text]);
    results.push({ language, expected, correct });
  });
  const allCorrect = results.every(result => result.correct);
  state.progress = scheduler.review(state.progress, entry.id, allCorrect);
  scheduler.save(state.progress);
  renderStats();
  elements.feedback.replaceChildren();
  const summary = makeElement("p", allCorrect ? "success" : "failure",
    allCorrect ? "All answers correct!" : "Review the answers below.");
  elements.feedback.append(summary);
  const list = makeElement("ul", "result-list");
  results.forEach(result => {
    const item = document.createElement("li");
    item.append(makeElement("strong", "", `${languageNames[result.language]}: ${result.correct ? "correct" : "not quite"}`));
    if (result.language === "ja") {
      const writings = makeElement("span", "japanese-writings");
      writings.append(document.createTextNode("Kanji/Japanese: "));
      japaneseAlternatives(result.expected).forEach((alternative, index) => {
        if (index) writings.append(document.createTextNode(" · "));
        writings.append(wordButton("ja", alternative));
        writings.append(document.createTextNode(` (${alternative.reading}, ${alternative.romaji})`));
      });
      item.append(writings);
    } else if (!result.correct) {
      item.append(document.createTextNode(" Expected: "));
      item.append(wordButton(result.language, result.expected));
    }
    list.append(item);
  });
  elements.feedback.append(list);
  elements.nextButton.hidden = false;
  elements.answerForm.querySelector("button[type=submit]").disabled = true;
}

async function loadVocabulary() {
  try {
    const response = await fetch("/api/vocabulary");
    if (!response.ok) throw new Error(`Server returned ${response.status}`);
    const data = await response.json();
    state.entries = data.entries || [];
    if (!state.entries.length) throw new Error("The vocabulary is empty");
    state.progress = scheduler.load();
    renderStats();
  } catch (error) {
    elements.setupCard.hidden = true;
    elements.errorCard.hidden = false;
    elements.errorMessage.textContent = error.message;
  }
}

elements.modeInputs.forEach(input => input.addEventListener("change", updateModeVisibility));
elements.startButton.addEventListener("click", chooseEntry);
elements.nextButton.addEventListener("click", chooseEntry);
elements.answerForm.addEventListener("submit", checkAnswers);
elements.closeSources.addEventListener("click", () => elements.sourcesDialog.close());
elements.sourcesDialog.addEventListener("click", event => {
  if (event.target === elements.sourcesDialog) elements.sourcesDialog.close();
});

updateModeVisibility();
loadVocabulary();
