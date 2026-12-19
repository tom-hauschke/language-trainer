import unittest

from language_trainer.wiktionary import parse_japanese_readings, parse_translations


class WiktionaryTests(unittest.TestCase):
    def test_translations_are_extracted(self):
        wikitext = """====Translations====
* German: {{tt+|de|hallo}}, {{tt+|de|guten Tag}}
* Spanish: {{tt+|es|hola}}
* Japanese: {{tt+|ja|今日は|tr=konnichi wa}}
"""
        parsed = parse_translations(wikitext)
        self.assertEqual(parsed["de"][0]["text"], "hallo")
        self.assertEqual(parsed["es"][0]["text"], "hola")
        self.assertEqual(parsed["ja"][0]["romaji"], "konnichi wa")

    def test_link_markup_is_cleaned(self):
        wikitext = "* Spanish: {{tt|es|[[hola|¡Hola!]]}}"
        self.assertEqual(parse_translations(wikitext)["es"][0]["text"], "hola")

    def test_japanese_readings_are_extracted(self):
        wikitext = """==Japanese==
====Pronunciation====
{{ja-pron|ほん}}
====Noun====
{{ja-noun|ほん}}
"""
        self.assertEqual(parse_japanese_readings(wikitext), ["ほん"])


if __name__ == "__main__":
    unittest.main()
