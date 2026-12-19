import html
import re
from urllib.parse import quote, urlencode

from .constants import WIKTIONARY_API_ENDPOINT, WIKTIONARY_LANGUAGE_NAMES
from .normalization import clean_japanese_reading, katakana_to_hiragana
from .source_client import SourceError, fetch_json, fetch_text


NAME_TO_CODE = {name: code for code, name in WIKTIONARY_LANGUAGE_NAMES.items()}
TRANSLATION_LINE = re.compile(
    r"^\*+\s*(English|German|Spanish|Japanese)\s*:\s*(.*)$", re.MULTILINE
)
TRANSLATION_TEMPLATE = re.compile(
    r"\{\{(?P<name>tt\+|tt|t\+|t\+|tt-|t-|t)\s*\|\s*(?P<lang>en|de|es|ja)\s*\|\s*(?P<text>[^}|]+)(?P<params>(?:\|[^{}]*)?)\}\}"
)
SENSE_TEMPLATE = re.compile(r"\{\{trans-(?:top|top-see)(?:\|([^}]*))?\}\}")
PART_OF_SPEECH_HEADINGS = {
    "Noun",
    "Verb",
    "Adjective",
    "Adverb",
    "Pronoun",
    "Preposition",
    "Conjunction",
    "Interjection",
    "Numeral",
    "Particle",
    "Phrase",
    "Expression",
}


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
    entry_url = f"https://{edition}.wiktionary.org/wiki/{quote(page.replace(' ', '_'), safe='/')}"
    try:
        payload = fetch_json(url)
    except SourceError:
        raw_url = f"https://{edition}.wiktionary.org/w/index.php?title={quote(page, safe='')}&action=raw"
        text = fetch_text(raw_url)
        if not text or text.lstrip().startswith(("<!DOCTYPE", "<html")):
            raise SourceError(f"Wiktionary has no entry for {page!r}")
        return text, entry_url
    if "parse" not in payload:
        raise ValueError(f"Wiktionary has no entry for {page!r}")
    return payload["parse"].get("wikitext", ""), entry_url


def parse_part_of_speech_headings(wikitext):
    headings = []
    for line in wikitext.splitlines():
        match = re.match(r"^={2,}\s*([^=]+?)\s*={2,}\s*$", line)
        if not match:
            continue
        heading = match.group(1).strip()
        if heading in PART_OF_SPEECH_HEADINGS and heading not in headings:
            headings.append(heading)
    return headings


def clean_wikitext(value):
    value = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", value)
    value = re.sub(r"<[^>]+>", "", value)
    value = value.replace("''", "").replace("[[", "").replace("]]", "")
    value = re.sub(r"^[|]+|[|]+$", "", value)
    return html.unescape(re.sub(r"\s+", " ", value)).strip()


def parse_translations(wikitext):
    translations = {code: [] for code in WIKTIONARY_LANGUAGE_NAMES}
    part_of_speech = ""
    sense = ""
    for line in wikitext.splitlines():
        heading_match = re.match(r"^={2,}\s*([^=]+?)\s*={2,}\s*$", line)
        if heading_match:
            heading = heading_match.group(1).strip()
            if heading in PART_OF_SPEECH_HEADINGS:
                part_of_speech = heading
                sense = ""
            elif heading in WIKTIONARY_LANGUAGE_NAMES.values():
                part_of_speech = ""
                sense = ""
        sense_match = SENSE_TEMPLATE.search(line)
        if sense_match:
            sense = clean_wikitext((sense_match.group(1) or "").split("|")[0])
        if "{{trans-bottom}}" in line:
            sense = ""
        line_match = TRANSLATION_LINE.match(line)
        if not line_match:
            continue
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
            translations[code].append(
                {
                    "text": text,
                    "romaji": romaji,
                    "part_of_speech": part_of_speech,
                    "sense": sense,
                }
            )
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
        reading = clean_japanese_reading(clean_wikitext(match.group(1)))
        if not reading or "%" in reading or "=" in reading:
            continue
        reading = katakana_to_hiragana(reading)
        if reading not in readings:
            readings.append(reading)
    return readings
