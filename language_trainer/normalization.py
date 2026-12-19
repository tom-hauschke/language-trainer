import re
import unicodedata


def normalize_text(value):
    value = unicodedata.normalize("NFKC", str(value or "")).casefold().strip()
    return re.sub(r"\s+", " ", value)


def normalize_answer(value):
    value = normalize_text(value)
    value = re.sub(r"[^\w\s]", "", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def normalize_romaji(value):
    value = normalize_text(value)
    value = value.translate(str.maketrans({"ā": "a", "ī": "i", "ū": "u", "ē": "e", "ō": "o"}))
    value = re.sub(r"[^a-z\s]", "", value)
    return re.sub(r"\s+", "", value)


def katakana_to_hiragana(value):
    return "".join(
        chr(ord(character) - 0x60) if "ァ" <= character <= "ヶ" else character
        for character in value
    )


def clean_japanese_reading(value):
    return "".join(
        character for character in value if "ぁ" <= character <= "ヶ" or character == "ー"
    )


def contains_kanji(value):
    return any("\u4e00" <= character <= "\u9fff" for character in value)


def contains_kana(value):
    return any(
        "\u3040" <= character <= "\u30ff" for character in value
    )
