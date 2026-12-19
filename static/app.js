const languageNames = {
  en: "English",
  de: "Deutsch",
  es: "Español",
  ja: "日本語",
};

const languageOrder = ["en", "de", "es", "ja"];
const state = {
  entries: [],
  currentEntry: null,
  sourceLanguage: null,
};

const elements = {
  stats: document.querySelector("#stats"),
  setupCard: document.querySelector("#setup-card"),
  quizCard: document.querySelector("#quiz-card"),
  errorCard: document.querySelector("#error-card"),
  errorMessage: document.querySelector("#error-message"),
  sourceLanguage: document.querySelector("#source-language"),
  startButton: document.querySelector("#start-button"),
  promptLanguage: document.querySelector("#prompt-language"),
  promptWord: document.querySelector("#prompt-word"),
  promptReading: document.querySelector("#prompt-reading"),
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
    const reading = makeElement("p", "source-reading", `Hiragana: ${translation.reading} · Romaji: ${translation.romaji}`);
    elements.sourcesContent.append(reading);
  }
  const confidence = makeElement("p", "confidence", `Confidence: ${translation.confidence || "unrated"}`);
  elements.sourcesContent.append(confidence);
  const list = makeElement("ul", "source-list");
  (translation.sources || []).forEach(source => {
    const item = document.createElement("li");
    const link = makeElement("a", "", source.name);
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
  const updated = state.entries[0]?.created_at ? new Date(state.entries[0].created_at).toLocaleDateString() : "unknown";
  elements.stats.textContent = `${state.entries.length} entries · ${wordCount} words · starter data ${updated}`;
}

function chooseEntry() {
  const selected = elements.sourceLanguage.value;
  const sourceLanguage = selected === "random"
    ? languageOrder[Math.floor(Math.random() * languageOrder.length)]
    : selected;
  const entry = state.entries[Math.floor(Math.random() * state.entries.length)];
  state.currentEntry = entry;
  state.sourceLanguage = sourceLanguage;
  renderQuiz();
}

function renderQuiz() {
  const entry = state.currentEntry;
  const source = entry.translations[state.sourceLanguage];
  elements.setupCard.hidden = true;
  elements.quizCard.hidden = false;
  elements.promptLanguage.textContent = languageNames[state.sourceLanguage];
  elements.promptWord.textContent = source.text;
  elements.promptWord.onclick = () => openSources(state.sourceLanguage, source);
  elements.promptReading.textContent = state.sourceLanguage === "ja"
    ? `Hiragana: ${source.reading} · Romaji: ${source.romaji}`
    : "";
  elements.answerFields.replaceChildren();
  elements.feedback.replaceChildren();
  elements.nextButton.hidden = true;
  elements.answerForm.querySelector("button[type=submit]").disabled = false;
  const targetLanguages = languageOrder.filter(language => language !== state.sourceLanguage);
  targetLanguages.forEach(language => {
    const field = makeElement("div", "answer-field");
    const label = makeElement("label", "", `Answer in ${languageNames[language]}`);
    label.htmlFor = `answer-${language}`;
    field.append(label);
    const input = document.createElement("input");
    input.id = `answer-${language}`;
    input.name = `answer-${language}`;
    input.autocomplete = "off";
    input.required = true;
    if (language === "ja") {
      input.lang = "ja";
      field.append(input);
      const readingLabel = makeElement("label", "", "Hiragana reading");
      readingLabel.htmlFor = `reading-${language}`;
      const readingInput = document.createElement("input");
      readingInput.id = `reading-${language}`;
      readingInput.name = `reading-${language}`;
      readingInput.lang = "ja";
      readingInput.autocomplete = "off";
      readingInput.required = true;
      field.append(readingLabel, readingInput);
      const romajiLabel = makeElement("label", "", "Romaji");
      romajiLabel.htmlFor = `romaji-${language}`;
      const romajiInput = document.createElement("input");
      romajiInput.id = `romaji-${language}`;
      romajiInput.name = `romaji-${language}`;
      romajiInput.autocomplete = "off";
      romajiInput.required = true;
      field.append(romajiLabel, romajiInput);
    } else {
      field.append(input);
    }
    elements.answerFields.append(field);
  });
}

function checkAnswers(event) {
  event.preventDefault();
  const entry = state.currentEntry;
  const targetLanguages = languageOrder.filter(language => language !== state.sourceLanguage);
  const results = [];
  targetLanguages.forEach(language => {
    const expected = entry.translations[language];
    const answer = document.querySelector(`#answer-${language}`).value;
    let correct = matches(answer, expected.accepted || [expected.text]);
    let readingCorrect = true;
    let romajiCorrect = true;
    if (language === "ja") {
      readingCorrect = matches(document.querySelector(`#reading-${language}`).value, expected.accepted_readings || [expected.reading], normalizeAnswer);
      romajiCorrect = matches(document.querySelector(`#romaji-${language}`).value, expected.accepted_romaji || [expected.romaji], normalizeRomaji);
      correct = correct && readingCorrect && romajiCorrect;
    }
    results.push({ language, expected, correct, readingCorrect, romajiCorrect });
  });
  elements.feedback.replaceChildren();
  const summary = makeElement("p", results.every(result => result.correct) ? "success" : "failure",
    results.every(result => result.correct) ? "All answers correct!" : "Review the answers below.");
  elements.feedback.append(summary);
  const list = makeElement("ul", "result-list");
  results.forEach(result => {
    const item = document.createElement("li");
    item.append(makeElement("strong", "", `${languageNames[result.language]}: ${result.correct ? "correct" : "not quite"}`));
    if (!result.correct) {
      item.append(document.createTextNode(" Expected: "));
      item.append(wordButton(result.language, result.expected));
      if (result.language === "ja") {
        item.append(makeElement("span", "", ` · ${result.expected.reading} · ${result.expected.romaji}`));
      }
    } else if (result.language === "ja") {
      item.append(makeElement("span", "", ` · ${result.expected.reading} · ${result.expected.romaji}`));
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
    renderStats();
  } catch (error) {
    elements.setupCard.hidden = true;
    elements.errorCard.hidden = false;
    elements.errorMessage.textContent = error.message;
  }
}

elements.startButton.addEventListener("click", chooseEntry);
elements.nextButton.addEventListener("click", chooseEntry);
elements.answerForm.addEventListener("submit", checkAnswers);
elements.closeSources.addEventListener("click", () => elements.sourcesDialog.close());
elements.sourcesDialog.addEventListener("click", event => {
  if (event.target === elements.sourcesDialog) elements.sourcesDialog.close();
});

loadVocabulary();
