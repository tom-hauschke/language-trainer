import tempfile
import unittest
from pathlib import Path

from language_trainer.vocabulary import load_vocabulary, save_vocabulary, validate_vocabulary


class VocabularyTests(unittest.TestCase):
    def test_japanese_entry_requires_reading_and_romaji(self):
        data = {
            "version": 1,
            "entries": [
                {
                    "id": "ja-test",
                    "translations": {"ja": {"text": "本", "reading": "", "romaji": "Hon"}},
                }
            ],
        }
        with self.assertRaises(ValueError):
            validate_vocabulary(data)

    def test_vocabulary_round_trip(self):
        data = {
            "version": 1,
            "entries": [
                {
                    "id": "ja-test",
                    "translations": {"ja": {"text": "本", "reading": "ほん", "romaji": "Hon"}},
                }
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "vocabulary.json"
            save_vocabulary(path, data)
            loaded = load_vocabulary(path)
        self.assertEqual(loaded["entries"][0]["translations"]["ja"]["reading"], "ほん")


if __name__ == "__main__":
    unittest.main()
