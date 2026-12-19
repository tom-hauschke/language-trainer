const SpacedRepetition = (() => {
  const storageKey = "language-trainer-progress-v1";
  const intervalsDays = [0, 1, 3, 7, 14, 30];
  const dayMs = 24 * 60 * 60 * 1000;

  function blank() {
    return { box: 0, due: 0, reviews: 0, correct: 0, incorrect: 0 };
  }

  function get(progress, entryId) {
    return { ...blank(), ...(progress[entryId] || {}) };
  }

  function dueEntries(entries, progress, now = Date.now()) {
    return entries
      .filter(entry => get(progress, entry.id).due <= now)
      .sort((first, second) => {
        const firstProgress = get(progress, first.id);
        const secondProgress = get(progress, second.id);
        return firstProgress.due - secondProgress.due || firstProgress.box - secondProgress.box;
      });
  }

  function review(progress, entryId, allCorrect, now = Date.now()) {
    const current = get(progress, entryId);
    const box = allCorrect
      ? Math.min(current.box + 1, intervalsDays.length - 1)
      : Math.max(0, current.box - 1);
    const due = allCorrect
      ? now + intervalsDays[box] * dayMs
      : now + 10 * 60 * 1000;
    progress[entryId] = {
      box,
      due,
      reviews: current.reviews + 1,
      correct: current.correct + (allCorrect ? 1 : 0),
      incorrect: current.incorrect + (allCorrect ? 0 : 1),
    };
    return progress;
  }

  function load() {
    try {
      const parsed = JSON.parse(localStorage.getItem(storageKey) || "{}");
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
    } catch {
      return {};
    }
  }

  function save(progress) {
    try {
      localStorage.setItem(storageKey, JSON.stringify(progress));
      return true;
    } catch {
      return false;
    }
  }

  return { get, dueEntries, review, load, save, intervalsDays };
})();

globalThis.SpacedRepetition = SpacedRepetition;
if (typeof module !== "undefined" && module.exports) module.exports = SpacedRepetition;
