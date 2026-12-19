import unittest

from language_trainer.importer import translation_matches


class ImporterTests(unittest.TestCase):
    def test_japanese_romaji_can_confirm_translation(self):
        result = {"text": "こんにちは", "romaji": "Kon'nichiwa"}
        candidate = {"text": "今日は", "romaji": "konnichi wa"}
        self.assertTrue(translation_matches(result, candidate, "ja"))

    def test_different_translations_do_not_match(self):
        self.assertFalse(
            translation_matches({"text": "Haus"}, {"text": "Hausboot"}, "de")
        )


if __name__ == "__main__":
    unittest.main()
