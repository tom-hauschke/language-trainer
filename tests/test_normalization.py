import unittest

from language_trainer.normalization import (
    clean_japanese_reading,
    katakana_to_hiragana,
    normalize_answer,
    normalize_romaji,
)


class NormalizationTests(unittest.TestCase):
    def test_katakana_becomes_hiragana(self):
        self.assertEqual(katakana_to_hiragana("コンニチハ"), "こんにちは")

    def test_answer_normalization_ignores_punctuation(self):
        self.assertEqual(normalize_answer("  Hallo! "), "hallo")

    def test_japanese_reading_removes_punctuation(self):
        self.assertEqual(clean_japanese_reading("すい. いき"), "すいいき")

    def test_romaji_normalization_handles_macrons_and_apostrophes(self):
        self.assertEqual(normalize_romaji("Kon’nichi wa"), normalize_romaji("konnichiwa"))
        self.assertEqual(normalize_romaji("Yūjin"), "yujin")


if __name__ == "__main__":
    unittest.main()
