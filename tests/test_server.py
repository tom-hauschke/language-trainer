import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

from server import LanguageTrainerHandler


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.data_path = Path(self.directory.name) / "vocabulary.json"
        self.data_path.write_text(json.dumps({"version": 1, "entries": []}), encoding="utf-8")
        LanguageTrainerHandler.data_path = self.data_path
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), LanguageTrainerHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.directory.cleanup()

    def test_health_endpoint(self):
        with urlopen(self.base_url + "/api/health") as response:
            self.assertEqual(json.load(response), {"status": "ok"})

    def test_index_is_served(self):
        with urlopen(self.base_url + "/") as response:
            self.assertIn(b"Language Trainer", response.read())


if __name__ == "__main__":
    unittest.main()
