# Language Trainer

A local-only vocabulary trainer for English, German, Spanish, and Japanese. It shows one word and asks for translations in the other three languages. Japanese answers accept Japanese text, hiragana, or romaji in one field, and the results show all three writings.

## Run locally

Requires Python 3.10 or newer. There are no third-party Python packages.

```bash
python3 server.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The server binds only to loopback and is intended for a single local user.

## Practice modes

- **Choose a language** keeps the selected prompt language for every word.
- **Random every word** selects a new prompt language each time and asks for translations into the other three languages.

## Spaced repetition

Progress is stored in browser local storage. Each four-language entry is one spaced-repetition item, so `book`, `Buch`, `libro`, and `本` share the same box and due date. Correct answers advance through 1, 3, 7, 14, and 30 day intervals; incorrect answers reduce the box and schedule a review in 10 minutes. Due entries are prioritized, and practice ahead is allowed when nothing is due.

## Vocabulary and sources

The starter dataset contains 10 common four-language entries, or 40 words total. Each translation stores its confidence and clickable source URLs. Links open readable Wiktionary, Google Translate, or GitHub pages rather than API responses. Multiple meanings are accepted when sources provide them; each Japanese alternative includes its own Japanese text, hiragana, and romaji. Translations and alternatives also store their part of speech, and the quiz only accepts answers with the same word type as the prompt.

The importer uses:

- Google Translate for candidate translations and Japanese romaji.
- Wiktionary, including translation subpages, to cross-check candidates and obtain Japanese readings.
- FrequencyWords for English, German, and Spanish frequency lists.
- The Wiktionary Japanese frequency list for Japanese candidates.

An entry is added by the nightly importer only when the sources agree. The importer filters common function words and tries at most five candidates per entry. Japanese entries are rejected if a matching hiragana reading or romaji cannot be found. Public services can rate-limit requests; failed candidates are skipped rather than written with incomplete data.

## Rebuild the starter dataset

This requires network access and may take several minutes:

```bash
python3 seed_data.py
```

## Add vocabulary nightly

Run the importer manually:

```bash
python3 nightly_update.py --entries 10
```

Each run adds up to 10 four-language entries, giving 10 new words in each language. To schedule it every night at 02:00, edit your user crontab:

```bash
crontab -e
```

Add a line like this, replacing the path with the absolute repository path:

```cron
0 2 * * * cd /absolute/path/to/language-trainer && /usr/bin/flock -n /tmp/language-trainer-nightly.lock /usr/bin/python3 nightly_update.py --entries 10 >> nightly.log 2>&1
```

## Tests

```bash
python3 -m unittest discover -s tests -v
node tests/spaced_repetition.test.js
```

## Project layout

- `server.py`: loopback-only web server and JSON API.
- `static/`: quiz interface, source viewer, and spaced-repetition scheduler.
- `data/vocabulary.json`: source-backed vocabulary store.
- `language_trainer/`: frequency, translation, Wiktionary, import, and validation logic.
- `nightly_update.py`: nightly import command.
- `seed_data.py`: starter dataset generator.
