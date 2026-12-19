import unittest

from language_trainer.frequency import parse_frequency_words, parse_japanese_frequency_wikitext


class FrequencyTests(unittest.TestCase):
    def test_frequency_words_are_filtered(self):
        words = parse_frequency_words("you 100\nthe 90\nhouse 80\n", "en")
        self.assertEqual([word["text"] for word in words], ["house"])

    def test_japanese_frequency_rows_are_parsed(self):
        wikitext = """|1 || {{l|ja|の}} || p. case
|2 || {{l|ja|事}} || n. thing
|3 || {{l|ja|言う}}、{{l|ja|いう}} || v. say
"""
        words = parse_japanese_frequency_wikitext(wikitext)
        self.assertEqual([word["text"] for word in words], ["事"])


if __name__ == "__main__":
    unittest.main()
