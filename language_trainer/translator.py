import html
import re
from urllib.parse import urlencode

from .constants import GOOGLE_TRANSLATE_ENDPOINT
from .source_client import fetch_json, make_source


def google_translate(word, source_language, target_language):
    query = urlencode(
        [
            ("client", "gtx"),
            ("sl", source_language),
            ("tl", target_language),
            ("dt", "t"),
            ("dt", "rm"),
            ("q", word),
        ]
    )
    url = f"{GOOGLE_TRANSLATE_ENDPOINT}?{query}"
    source_url = "https://translate.google.com/?" + urlencode(
        {"sl": source_language, "tl": target_language, "text": word, "op": "translate"}
    )
    payload = fetch_json(url)
    segments = payload[0] if payload and isinstance(payload[0], list) else []
    text_parts = []
    romaji_parts = []
    for segment in segments:
        if not isinstance(segment, list):
            continue
        if len(segment) > 0 and segment[0]:
            text_parts.append(str(segment[0]))
        for index in (2, 3):
            if len(segment) > index and segment[index] and re.search(r"[A-Za-z]", str(segment[index])):
                romaji_parts.append(str(segment[index]))
                break
    text = html.unescape(re.sub(r"\s+", " ", " ".join(text_parts)).strip())
    romaji = html.unescape(re.sub(r"\s+", " ", " ".join(romaji_parts)).strip())
    if not text:
        raise ValueError(f"No translation returned for {word!r}")
    return {
        "text": text,
        "romaji": romaji,
        "source": make_source(
            "Google Translate",
            source_url,
            None,
            f"Google Translate: {source_language} → {target_language}",
        ),
    }
