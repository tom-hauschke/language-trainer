import copy
import json
import os
import tempfile
from datetime import datetime, timezone

from .normalization import normalize_text


DEFAULT_VOCABULARY = {
    "version": 1,
    "updated_at": None,
    "last_run": None,
    "entries": [],
    "frequency_indices": {},
}


def load_vocabulary(path):
    if not os.path.exists(path):
        return copy.deepcopy(DEFAULT_VOCABULARY)
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    validate_vocabulary(data)
    return data


def save_vocabulary(path, data):
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    validate_vocabulary(data)
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    descriptor, temporary_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temporary_path, path)
    finally:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)


def validate_vocabulary(data):
    if data.get("version") != 1:
        raise ValueError("Unsupported vocabulary version")
    for entry in data.get("entries", []):
        japanese = entry.get("translations", {}).get("ja")
        if japanese and (not japanese.get("reading") or not japanese.get("romaji")):
            raise ValueError(f"Japanese entry {entry.get('id')} is missing reading or romaji")


def add_entry(data, entry):
    entry_id = entry["id"]
    data.setdefault("entries", [])
    if any(existing["id"] == entry_id for existing in data["entries"]):
        return False
    data["entries"].append(entry)
    return True


def existing_words(data):
    words = {language: set() for language in ("en", "de", "es", "ja")}
    for entry in data.get("entries", []):
        for language, translation in entry.get("translations", {}).items():
            words.setdefault(language, set()).add(normalize_text(translation["text"]))
    return words


def touch_last_run(data):
    data["last_run"] = datetime.now(timezone.utc).isoformat()
