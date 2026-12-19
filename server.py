import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from language_trainer.vocabulary import load_vocabulary


ROOT = Path(__file__).resolve().parent
DEFAULT_DATA = ROOT / "data" / "vocabulary.json"
STATIC_ROOT = ROOT / "static"


class LanguageTrainerHandler(BaseHTTPRequestHandler):
    data_path = DEFAULT_DATA

    def do_GET(self):
        if self.path == "/api/health":
            self.send_json({"status": "ok"})
            return
        if self.path == "/api/vocabulary":
            self.send_json(load_vocabulary(self.data_path))
            return
        if self.path == "/" or self.path == "/index.html":
            self.send_file(STATIC_ROOT / "index.html")
            return
        if self.path.startswith("/static/"):
            requested = (STATIC_ROOT / self.path.removeprefix("/static/")).resolve()
            try:
                requested.relative_to(STATIC_ROOT.resolve())
            except ValueError:
                self.send_error(404)
                return
            self.send_file(requested)
            return
        self.send_error(404)

    def send_json(self, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path):
        if not path.is_file():
            self.send_error(404)
            return
        content_types = {
            ".html": "text/html; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8",
        }
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_types.get(path.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description="Run the local language trainer")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    args = parser.parse_args()
    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("The app only binds to loopback")
    LanguageTrainerHandler.data_path = args.data
    server = ThreadingHTTPServer((args.host, args.port), LanguageTrainerHandler)
    print(f"Language Trainer: http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
