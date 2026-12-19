import html
import re
from urllib.parse import quote, urlencode

from .constants import WIKTIONARY_API_ENDPOINT, WIKTIONARY_LANGUAGE_NAMES
from .normalization import katakana_to_hiragana
from .source_client import fetch_json


NAME_TO_CODE = {name: code for code, name in WIKTIONARY_LANGUAGE_NAMES.items()}
TRANSLATION_LINE = re.compile(
    r"^\*+\s*(English|German|Spanish|Japanese)\s*:\s*(.*)$", re.MULTILINE
)
TRANSLATION_TEMPLATE = re.compile(
    r"\{\{(?P<name>tt\+|tt|t\+|t\+|tt-|t-|t)\s*\|\s*(?P<lang>en|de|es|ja)\s*\|\s*(?P<text>[^}|]+)(?P<params>(?:\|[^{}]*)?)\}\}"
)


def fetch_wiktionary(page, edition="en"):
    url = WIKTIONARY_API_ENDPOINT.format(edition=edition) + "?" + urlencode(
        {
            "action": "parse",
            "page": page,
            "prop": "wikitext",
            "format": "json",
            "formatversion": "2",
        }
    )
    payload = fetch_json(url)
    if "parse" not in payload:
        raise ValueError(f"Wiktionary has no entry for {page!r}")
    entry_url = f"https://{edition}.wiktionary.org/wiki/{quote(page.replace(' ', '_'), safe='/')}"
    return payload["parse"].get("wikitext", ""), entry_url


def clean_wikitext(value):
    value = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", value)
    value = re.sub(r"<[^>]+>", "", value)
    value = value.replace("''", "").replace("[[", "").replace("]]", "")
    value = re.sub(r"^[|]+|[|]+$", "", value)
    return html.unescape(re.sub(r"\s+", " ", value)).strip()


def parse_translations(wikitext):
    translations = {code: [] for code in WIKTIONARY_LANGUAGE_NAMES}
    for line_match in TRANSLATION_LINE.finditer(wikitext):
        language_name, body = line_match.groups()
        code = NAME_TO_CODE[language_name]
        for template_match in TRANSLATION_TEMPLATE.finditer(body):
            template = template_match.groupdict()
            if template["lang"] != code:
                continue
            text = clean_wikitext(template["text"])
            if not text:
                continue
            romaji_match = re.search(r"(?:^|\|)tr=([^}|]+)", template["params"] or "")
            romaji = clean_wikitext(romaji_match.group(1)) if romaji_match else ""
            translations[code].append({"text": text, "romaji": romaji})
    return translations


def parse_japanese_readings(wikitext):
    section_match = re.search(
        r"^==Japanese==\s*$(.*?)(?=^==[^=])", wikitext, re.MULTILINE | re.DOTALL
    )
    section = section_match.group(1) if section_match else wikitext
    readings = []
    for match in re.finditer(
        r"\{\{(?:ja-pron|ja-noun|ja-kanjitab|ja-pos|ja-interj|ja-adv|ja-adj-i|ja-adj-na|ja-verb|ja-expr|ja-suffix|ja-prefix)\|([^}|]+)",
        section,
    ):
        reading = clean_wikitext(match.group(1))
        if not reading or "%" in reading or "=" in reading:
            continue
        if not any("ぁ" <= character <= "ヶ" for character in reading):
            continue
        reading = katakana_to_hiragana(reading)
        if reading not in readings:
            readings.append(reading)
    return readings
