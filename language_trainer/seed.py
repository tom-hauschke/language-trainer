import argparse
from datetime import datetime, timezone
from pathlib import Path

from .constants import FREQUENCY_URLS, LANGUAGES
from .frequency import fetch_frequency_words
from .importer import EntryBuilder, unique_sources
from .normalization import normalize_text
from .source_client import make_source
from .vocabulary import save_vocabulary


SEED_WORDS = ["hello", "house", "water", "book", "friend", "food", "time", "day", "name", "work"]


class SeedBuilder(EntryBuilder):
    def __init__(self):
        super().__init__()
        self.frequency_cache = {}

    def frequency_source(self, language, text):
        if language not in self.frequency_cache:
            self.frequency_cache[language] = fetch_frequency_words(language)
        for candidate in self.frequency_cache[language]:
            if normalize_text(candidate["text"]) == normalize_text(text):
                name = "FrequencyWords" if language != "ja" else "Wiktionary frequency list"
                return make_source(name, candidate["source_url"], self.retrieved_at)
        return make_source(
            "Frequency list reference" if language != "ja" else "Wiktionary frequency list",
            FREQUENCY_URLS[language],
            self.retrieved_at,
        )


def build_seed_data(output_path):
    builder = SeedBuilder()
    entries = []
    for word in SEED_WORDS:
        entry = builder.build_entry("en", word, strict=True)
        for language, translation in entry["translations"].items():
            frequency_source = builder.frequency_source(language, translation["text"])
            translation["sources"] = unique_sources(translation["sources"] + [frequency_source])
            entry["frequency_sources"].append(frequency_source)
        entry["frequency_sources"] = unique_sources(entry["frequency_sources"])
        entries.append(entry)
    data = {
        "version": 1,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "last_run": datetime.now(timezone.utc).isoformat(),
        "entries": entries,
        "frequency_indices": {},
    }
    save_vocabulary(output_path, data)
    return data


def main():
    parser = argparse.ArgumentParser(description="Build the initial source-backed vocabulary")
    parser.add_argument("--output", type=Path, default=Path("data/vocabulary.json"))
    args = parser.parse_args()
    data = build_seed_data(args.output)
    print(f"Wrote {len(data['entries'])} entries to {args.output}")


if __name__ == "__main__":
    main()
