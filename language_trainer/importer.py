import hashlib
import re
from datetime import datetime, timezone

from .constants import LANGUAGES
from .frequency import fetch_frequency_words
from .normalization import (
    contains_kana,
    contains_kanji,
    katakana_to_hiragana,
    clean_japanese_reading,
    normalize_answer,
    normalize_romaji,
    normalize_text,
)
from .source_client import make_source
from .translator import google_translate
from .vocabulary import add_entry, existing_words, load_vocabulary, save_vocabulary, touch_last_run
from .wiktionary import (
    fetch_wiktionary,
    parse_japanese_readings,
    parse_part_of_speech_headings,
    parse_translations,
)


class EntryVerificationError(ValueError):
    pass


def unique_sources(sources):
    result = []
    seen = set()
    for source in sources:
        if not source or source["url"] in seen:
            continue
        seen.add(source["url"])
        result.append(source)
    return result


def translation_matches(result, candidate, target_language):
    if normalize_answer(result.get("text")) == normalize_answer(candidate.get("text")):
        return True
    if target_language == "ja" and result.get("romaji") and candidate.get("romaji"):
        return normalize_romaji(result["romaji"]) == normalize_romaji(candidate["romaji"])
    return False


def normalize_part_of_speech(value):
    value = (value or "").strip().lower()
    return {"expression": "phrase"}.get(value, value)


def result_part_of_speech(result, candidates):
    for group in result.get("dictionary", []):
        if any(normalize_answer(term) == normalize_answer(result["text"]) for term in group["terms"]):
            return normalize_part_of_speech(group["part_of_speech"])
    for candidate in candidates:
        part_of_speech = normalize_part_of_speech(candidate.get("part_of_speech"))
        if part_of_speech:
            return part_of_speech
    return ""


def unique_alternatives(alternatives):
    result = []
    seen = set()
    for alternative in alternatives:
        key = (normalize_answer(alternative["text"]), alternative.get("part_of_speech", ""))
        if key not in seen:
            seen.add(key)
            result.append(alternative)
    return result


def unique_values(values, normalizer=normalize_answer):
    result = []
    seen = set()
    for value in values:
        if not value:
            continue
        key = normalizer(value)
        if key and key not in seen:
            seen.add(key)
            result.append(value)
    return result


def candidates_for_meanings(candidates, matching_candidates):
    if not matching_candidates:
        return candidates
    groups = {
        (candidate.get("part_of_speech", ""), candidate.get("sense", ""))
        for candidate in matching_candidates
    }
    relevant = [
        candidate
        for candidate in candidates
        if (candidate.get("part_of_speech", ""), candidate.get("sense", "")) in groups
    ]
    return relevant or matching_candidates


def japanese_candidate_writings(candidate):
    readings = []
    romajis = []
    for part in re.split(r"[,、]", candidate.get("romaji", "")):
        part = part.strip()
        if not part:
            continue
        if contains_kana(part):
            readings.append(clean_japanese_reading(katakana_to_hiragana(part)))
        elif re.search(r"[A-Za-z]", part):
            romajis.append(part)
    text = candidate["text"]
    if contains_kana(text) and not contains_kanji(text) and not readings:
        readings = [clean_japanese_reading(katakana_to_hiragana(text))]
    return readings, romajis


class EntryBuilder:
    def __init__(self, retrieved_at=None):
        self.retrieved_at = retrieved_at or datetime.now(timezone.utc).isoformat()
        self.google_cache = {}
        self.wiki_cache = {}

    def google(self, word, source_language, target_language):
        key = (word, source_language, target_language)
        if key not in self.google_cache:
            result = google_translate(word, source_language, target_language)
            result["source"]["retrieved_at"] = self.retrieved_at
            self.google_cache[key] = result
        return self.google_cache[key]

    def wiki(self, page):
        cache_key = page
        if cache_key not in self.wiki_cache:
            try:
                text, url = fetch_wiktionary(page)
            except ValueError:
                lowercase_page = page.lower()
                if lowercase_page == page:
                    raise
                text, url = fetch_wiktionary(lowercase_page)
                page = lowercase_page
            sources = [make_source("Wiktionary", url, self.retrieved_at, f"Wiktionary: {page}")]
            combined = text
            if re.search(r"\{\{see translation subpage\|", text):
                try:
                    subtext, suburl = fetch_wiktionary(f"{page}/translations")
                except Exception:
                    subtext, suburl = "", None
                if subtext:
                    combined += "\n" + subtext
                    sources.append(
                        make_source("Wiktionary", suburl, self.retrieved_at, f"Wiktionary: {page}/translations")
                    )
            self.wiki_cache[cache_key] = (combined, sources)
        return self.wiki_cache[cache_key]

    def japanese_details(self, text, google_result=None):
        wiki_sources = []
        readings = []
        if contains_kanji(text):
            wikitext, wiki_sources = self.wiki(text)
            readings = parse_japanese_readings(wikitext)
        elif contains_kana(text):
            readings = [clean_japanese_reading(katakana_to_hiragana(text))]
        if google_result is None or not google_result.get("romaji"):
            google_result = self.google(text, "ja", "en")
        romaji = google_result.get("romaji", "")
        if not romaji:
            raise EntryVerificationError(f"No romaji found for {text!r}")
        reading = ""
        for candidate in readings:
            candidate_result = self.google(candidate, "ja", "en")
            if normalize_romaji(candidate_result.get("romaji")) == normalize_romaji(romaji):
                reading = candidate
                break
        if not reading and len(readings) == 1:
            reading = readings[0]
        if not reading:
            raise EntryVerificationError(f"Could not match a hiragana reading for {text!r}")
        sources = [google_result["source"]]
        sources.extend(wiki_sources)
        return {
            "text": text,
            "reading": reading,
            "romaji": romaji,
            "accepted": [text],
            "accepted_readings": [reading],
            "accepted_romaji": [romaji],
            "sources": unique_sources(sources),
        }

    def japanese_alternatives(self, result, candidates, wiki_sources, primary_part_of_speech=""):
        alternatives = []
        seen_texts = set()

        def add(details, part_of_speech=""):
            text_key = normalize_answer(details["text"])
            if not text_key or text_key in seen_texts:
                return
            seen_texts.add(text_key)
            details["part_of_speech"] = normalize_part_of_speech(
                part_of_speech or details.get("part_of_speech", "")
            )
            details["sources"] = unique_sources([*details.get("sources", []), *wiki_sources])
            alternatives.append(details)

        add(self.japanese_details(result["text"], result), primary_part_of_speech)
        for candidate in candidates:
            if len(alternatives) >= 4:
                break
            readings, romajis = japanese_candidate_writings(candidate)
            added = False
            if readings and romajis:
                add(
                    {
                        "text": candidate["text"],
                        "reading": readings[0],
                        "romaji": romajis[0],
                        "part_of_speech": candidate.get("part_of_speech", ""),
                        "sources": [],
                    }
                )
                added = True
            if not added:
                try:
                    add(
                        self.japanese_details(candidate["text"]),
                        candidate.get("part_of_speech", ""),
                    )
                except Exception:
                    continue
        return alternatives

    def build_entry(self, source_language, source_text, frequency_source=None, strict=True):
        if source_language not in LANGUAGES:
            raise ValueError(f"Unsupported language: {source_language}")
        if source_language == "en":
            english_result = {"text": source_text, "romaji": "", "source": None}
        else:
            english_result = self.google(source_text, source_language, "en")
        wikitext, wiki_sources = self.wiki(english_result["text"])
        parsed = parse_translations(wikitext)
        source_headings = parse_part_of_speech_headings(wikitext)
        issues = []
        translations = {}
        dictionary_pos_options = []
        source_result = {
            "text": source_text,
            "romaji": english_result.get("romaji", "") if source_language == "ja" else "",
        }
        source_verified = source_language == "en" or any(
            translation_matches(source_result, candidate, source_language)
            for candidate in parsed.get(source_language, [])
        )
        if not source_verified:
            issues.append(f"Wiktionary did not confirm the source word {source_text!r}")
        for target_language in LANGUAGES:
            if target_language == source_language:
                if target_language == "ja":
                    details = self.japanese_details(source_text, english_result)
                else:
                    details = {"text": source_text, "accepted": [source_text], "sources": []}
                sources = [frequency_source, *wiki_sources]
                if source_language != "en":
                    sources.append(english_result["source"])
                details["sources"] = unique_sources(details.get("sources", []) + sources)
                details["confidence"] = "high"
                translations[target_language] = details
                continue
            candidates = parsed.get(target_language, [])
            if source_language == "en":
                result = self.google(source_text, "en", target_language)
                result_sources = [result["source"]]
            elif target_language == "en":
                result = english_result
                result_sources = [result["source"]]
            else:
                direct_result = self.google(source_text, source_language, target_language)
                direct_matches = any(
                    translation_matches(direct_result, candidate, target_language)
                    for candidate in candidates
                )
                if direct_matches:
                    result = direct_result
                    result_sources = [result["source"]]
                else:
                    result = self.google(english_result["text"], "en", target_language)
                    result_sources = [result["source"], english_result["source"]]
            matching_candidates = [
                candidate for candidate in candidates if translation_matches(result, candidate, target_language)
            ]
            relevant_candidates = candidates_for_meanings(candidates, matching_candidates)
            dictionary_candidates = []
            for group in result.get("dictionary", []):
                for term in group["terms"][:2]:
                    if normalize_answer(term) != normalize_answer(result["text"]):
                        dictionary_candidates.append(
                            {
                                "text": term,
                                "romaji": "",
                                "part_of_speech": group["part_of_speech"],
                                "sense": "dictionary",
                            }
                        )
            alternative_candidates = dictionary_candidates + relevant_candidates
            primary_part_of_speech = result_part_of_speech(result, matching_candidates or relevant_candidates)
            if not primary_part_of_speech and alternative_candidates:
                primary_part_of_speech = normalize_part_of_speech(
                    alternative_candidates[0].get("part_of_speech")
                )
            for group in result.get("dictionary", []):
                dictionary_pos_options.append(normalize_part_of_speech(group["part_of_speech"]))
            pivot_target = source_language != "en" and target_language == "en"
            verified = source_verified and (pivot_target or bool(matching_candidates))
            if pivot_target and normalize_answer(result["text"]) != normalize_answer(english_result["text"]):
                verified = False
            if not verified:
                issues.append(f"Could not cross-check {source_language}->{target_language} for {source_text!r}")
            if target_language == "ja":
                alternatives = self.japanese_alternatives(
                    result,
                    alternative_candidates,
                    wiki_sources,
                    primary_part_of_speech,
                )
                details = dict(alternatives[0])
                details["alternatives"] = alternatives
                details["accepted"] = unique_values([alternative["text"] for alternative in alternatives])
                details["accepted_readings"] = unique_values(
                    [alternative["reading"] for alternative in alternatives]
                )
                details["accepted_romaji"] = unique_values(
                    [alternative["romaji"] for alternative in alternatives], normalize_romaji
                )
                details["sources"] = unique_sources(
                    [
                        *details.get("sources", []),
                        *result_sources,
                        *wiki_sources,
                        *(source for alternative in alternatives for source in alternative.get("sources", [])),
                    ]
                )
            else:
                alternatives = [
                    {
                        "text": result["text"],
                        "part_of_speech": primary_part_of_speech,
                        "sources": [*result_sources, *wiki_sources],
                    }
                ]
                alternatives.extend(
                    {
                        "text": candidate["text"],
                        "part_of_speech": normalize_part_of_speech(candidate.get("part_of_speech")),
                        "sources": wiki_sources,
                    }
                    for candidate in alternative_candidates
                )
                alternatives = unique_alternatives(alternatives)
                details = {
                    "text": result["text"],
                    "part_of_speech": primary_part_of_speech,
                    "alternatives": alternatives,
                    "accepted": unique_values([alternative["text"] for alternative in alternatives]),
                    "sources": [*result_sources, *wiki_sources],
                }
            details["confidence"] = "high" if verified else "medium"
            translations[target_language] = details
        source_candidates = [
            candidate
            for candidate in parsed.get(source_language, [])
            if translation_matches(source_result, candidate, source_language)
        ]
        if source_candidates:
            source_part_of_speech = normalize_part_of_speech(source_candidates[0].get("part_of_speech"))
        elif source_headings:
            source_part_of_speech = normalize_part_of_speech(source_headings[0])
        elif source_language == "en":
            source_part_of_speech = next((pos for pos in dictionary_pos_options if pos), "")
        else:
            source_part_of_speech = next(
                (
                    details.get("part_of_speech", "")
                    for language, details in translations.items()
                    if language != source_language and details.get("part_of_speech")
                ),
                "",
            )
        translations[source_language]["part_of_speech"] = source_part_of_speech
        for language, details in translations.items():
            if not details.get("part_of_speech"):
                issues.append(f"Could not determine word type for {language}")
        if strict and issues:
            raise EntryVerificationError("; ".join(issues))
        digest = hashlib.sha1(f"{source_language}:{source_text}".encode("utf-8")).hexdigest()[:10]
        entry = {
            "id": f"{source_language}-{digest}",
            "source_language": source_language,
            "created_at": self.retrieved_at,
            "frequency_sources": [frequency_source] if frequency_source else [],
            "translations": translations,
            "issues": issues,
        }
        return entry


def run_nightly(data_path, entries_per_run=10):
    data = load_vocabulary(data_path)
    builder = EntryBuilder()
    words = existing_words(data)
    frequency_cache = {}
    added = 0
    attempted = 0
    failures = 0
    for index in range(entries_per_run):
        source_language = list(LANGUAGES)[index % len(LANGUAGES)]
        if source_language not in frequency_cache:
            frequency_cache[source_language] = fetch_frequency_words(source_language)
        candidates = frequency_cache[source_language]
        start = data.setdefault("frequency_indices", {}).get(source_language, 0)
        candidate_limit = min(len(candidates), start + 5)
        for candidate_index in range(start, candidate_limit):
            candidate = candidates[candidate_index]
            attempted += 1
            if normalize_text(candidate["text"]) in words.get(source_language, set()):
                data["frequency_indices"][source_language] = candidate_index + 1
                continue
            frequency_source = make_source(
                "FrequencyWords" if source_language != "ja" else "Wiktionary frequency list",
                candidate["source_url"],
                builder.retrieved_at,
            )
            try:
                entry = builder.build_entry(
                    source_language,
                    candidate["text"],
                    frequency_source=frequency_source,
                    strict=True,
                )
            except Exception:
                failures += 1
                data["frequency_indices"][source_language] = candidate_index + 1
                continue
            if add_entry(data, entry):
                added += 1
                for language, translation in entry["translations"].items():
                    words.setdefault(language, set()).add(normalize_text(translation["text"]))
                data["frequency_indices"][source_language] = candidate_index + 1
                save_vocabulary(data_path, data)
                break
        else:
            data["frequency_indices"][source_language] = candidate_limit
    touch_last_run(data)
    save_vocabulary(data_path, data)
    return {"added": added, "attempted": attempted, "failures": failures}
