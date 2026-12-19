import unittest

from language_trainer.importer import candidates_for_meanings, japanese_candidate_writings, translation_matches


class ImporterTests(unittest.TestCase):
    def test_japanese_romaji_can_confirm_translation(self):
        result = {"text": "こんにちは", "romaji": "Kon'nichiwa"}
        candidate = {"text": "今日は", "romaji": "konnichi wa"}
        self.assertTrue(translation_matches(result, candidate, "ja"))

    def test_candidates_are_limited_to_matching_senses(self):
        candidates = [
            {"text": "家", "part_of_speech": "Noun", "sense": "abode"},
            {"text": "建物", "part_of_speech": "Noun", "sense": "abode"},
            {"text": "水をやる", "part_of_speech": "Verb", "sense": "to water"},
        ]
        matching = [candidates[0]]
        self.assertEqual(candidates_for_meanings(candidates, matching), candidates[:2])

    def test_japanese_candidate_writings_are_split(self):
        readings, romajis = japanese_candidate_writings(
            {"text": "家", "romaji": "いえ, ie, うち, uchi"}
        )
        self.assertEqual(readings, ["いえ", "うち"])
        self.assertEqual(romajis, ["ie", "uchi"])

    def test_different_translations_do_not_match(self):
        self.assertFalse(
            translation_matches({"text": "Haus"}, {"text": "Hausboot"}, "de")
        )


if __name__ == "__main__":
    unittest.main()
