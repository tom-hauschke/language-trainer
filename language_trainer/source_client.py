import json
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .constants import USER_AGENT


class SourceError(RuntimeError):
    pass


def fetch_text(url):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=25) as response:
                return response.read().decode("utf-8")
        except HTTPError as exc:
            if exc.code in {421, 429, 503} and attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise SourceError(f"Could not fetch {url}: {exc}") from exc
        except Exception as exc:
            raise SourceError(f"Could not fetch {url}: {exc}") from exc
    raise SourceError(f"Could not fetch {url}: rate limit persisted")


def fetch_json(url):
    try:
        return json.loads(fetch_text(url))
    except (ValueError, TypeError) as exc:
        raise SourceError(f"Invalid JSON from {url}: {exc}") from exc


def make_source(name, url, retrieved_at):
    return {"name": name, "url": url, "retrieved_at": retrieved_at}
