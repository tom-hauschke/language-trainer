import re
from urllib.parse import urlencode

from .constants import FREQUENCY_DOWNLOAD_URLS, FREQUENCY_URLS, WIKTIONARY_API_ENDPOINT
from .normalization import normalize_text
from .source_client import fetch_json, fetch_text


FUNCTION_WORDS = {
    "en": set(
        "a an the to of and or but if in on at by for from with into over under than this that these those it its he she they we you i me my your our their his her him them us is are was were be been being do does did have has had am not no yes can could would should will shall may might must what all so just there here right out about up don now oh one come well how yeah got".split()
    ),
    "de": set(
        "der die das den dem des ein eine einer einem einen und oder aber in im am an auf mit nach von zu zum zur ist sind war waren sein haben hat hatte nicht kein keine ich du er sie es wir ihr mich mir dich dir uns euch mein meine dein deine dass ja wie so hier für wenn nein habe bin noch nur da sich was hast kann gut auch schon als mal jetzt ihn dann aus sowie sehr".split()
    ),
    "es": set(
        "el la los las un una unos unas de del que en y o a al con contra cual cuando donde desde durante e era erais eran eras es esa esas eso como cual quais el ella ellas ellos en entre era erais eran eras es esa esas eso os le les lo mas pero sin sobre su sus uno ya yo tu tus no por qué me se te para está mi sí si bien aquí más esto todo estoy ahora muy ha esta así vamos algo hay bueno tengo también".split()
    ),
}

JAPANESE_PARTICLES = {"の", "に", "は", "た", "を", "だ", "が", "て", "と", "ます", "も", "で", "れる", "という", "です", "ない", "ね", "よ", "か", "や", "ば", "ず", "ので", "その", "この", "それ", "何", "けれど", "そう", "のです", "んです", "てしまう", "ている", "てる", "これ", "もう", "である", "無い"}


def parse_frequency_words(text, language):
    words = []
    for line in text.splitlines():
        parts = line.rsplit(" ", 1)
        if len(parts) != 2 or not parts[1].isdigit():
            continue
        word = parts[0].strip()
        if not is_usable_word(word, language):
            continue
        words.append(
            {
                "text": word,
                "rank": len(words) + 1,
                "frequency": int(parts[1]),
                "source_url": FREQUENCY_URLS[language],
            }
        )
    return words


def parse_japanese_frequency_wikitext(text):
    words = []
    row_pattern = re.compile(r"^\|\s*(\d+)\s*\|\|\s*(.*?)\s*\|\|\s*(.*?)\s*$", re.MULTILINE)
    for match in row_pattern.finditer(text):
        rank, body, meaning = match.groups()
        candidates = re.findall(r"\{\{l\|ja\|([^}|]+)", body)
        if len(candidates) != 1 or "、" in body or "【" in body:
            continue
        if meaning.startswith(("p.", "aux.", "prefix", "suffix")):
            continue
        word = candidates[0].strip()
        if word in JAPANESE_PARTICLES or not is_usable_word(word, "ja"):
            continue
        words.append(
            {
                "text": word,
                "rank": int(rank),
                "frequency": None,
                "source_url": FREQUENCY_URLS["ja"],
            }
        )
    return words


def is_usable_word(word, language):
    if not word or len(word) > 40 or any(character.isspace() for character in word):
        return False
    if language == "ja":
        return any("\u3040" <= character <= "\u9fff" for character in word)
    if not word.isalpha() or "'" in word or "-" in word:
        return False
    return normalize_text(word) not in FUNCTION_WORDS.get(language, set())


def fetch_frequency_words(language):
    if language == "ja":
        url = WIKTIONARY_API_ENDPOINT.format(edition="en") + "?" + urlencode(
            {
                "action": "parse",
                "page": "Wiktionary:Frequency lists/Japanese/5000 Most Frequent Words",
                "prop": "wikitext",
                "format": "json",
                "formatversion": "2",
            }
        )
        payload = fetch_json(url)
        text = payload.get("parse", {}).get("wikitext", "")
        return parse_japanese_frequency_wikitext(text)
    return parse_frequency_words(fetch_text(FREQUENCY_DOWNLOAD_URLS[language]), language)
