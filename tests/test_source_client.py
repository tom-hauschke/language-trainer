import unittest

from language_trainer.source_client import humanize_source_url


class SourceClientTests(unittest.TestCase):
    def test_wiktionary_api_url_becomes_entry_url(self):
        url = "https://en.wiktionary.org/w/api.php?action=parse&page=house&prop=wikitext&format=json"
        self.assertEqual(humanize_source_url(url), "https://en.wiktionary.org/wiki/house")

    def test_google_api_url_becomes_translate_url(self):
        url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=es&dt=t&q=hello"
        self.assertEqual(
            humanize_source_url(url),
            "https://translate.google.com/?sl=en&tl=es&text=hello&op=translate",
        )

    def test_raw_frequency_url_becomes_github_url(self):
        url = "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/en/en_50k.txt"
        self.assertEqual(
            humanize_source_url(url),
            "https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/en/en_50k.txt",
        )


if __name__ == "__main__":
    unittest.main()
