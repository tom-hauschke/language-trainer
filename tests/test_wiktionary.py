import unittest

from language_trainer.wiktionary import parse_japanese_readings, parse_part_of_speech_headings, parse_translations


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

    def test_part_of_speech_headings_are_preserved(self):
        wikitext = "==English==\n===Noun===\n===Verb===\n===Noun===\n"
        self.assertEqual(parse_part_of_speech_headings(wikitext), ["Noun", "Verb"])

    def test_translation_sense_metadata_is_preserved(self):
        wikitext = """===Noun===
====Translations====
{{trans-top|abode}}
* Japanese: {{tt+|ja|家|tr=ie}}
{{trans-bottom}}
===Verb===
====Translations====
{{trans-top|to house}}
* Japanese: {{tt+|ja|家%屋|tr=ie}}
"""
        parsed = parse_translations(wikitext)
        self.assertEqual(parsed["ja"][0]["part_of_speech"], "Noun")
        self.assertEqual(parsed["ja"][0]["sense"], "abode")
        self.assertEqual(parsed["ja"][1]["part_of_speech"], "Verb")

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
