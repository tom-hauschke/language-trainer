import json
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, urlencode, urlparse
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


def humanize_source_url(url):
    try:
        parsed = urlparse(url)
    except ValueError:
        return url
    if parsed.netloc == "translate.googleapis.com" and parsed.path == "/translate_a/single":
        params = parse_qs(parsed.query)
        source = params.get("sl", [""])[0]
        target = params.get("tl", [""])[0]
        word = params.get("q", [""])[0]
        if source and target and word:
            return "https://translate.google.com/?" + urlencode(
                {"sl": source, "tl": target, "text": word, "op": "translate"}
            )
    if parsed.netloc.endswith(".wiktionary.org") and parsed.path == "/w/api.php":
        page = parse_qs(parsed.query).get("page", [""])[0]
        if page:
            edition = parsed.netloc.split(".")[0]
            return f"https://{edition}.wiktionary.org/wiki/{quote(page.replace(' ', '_'), safe='/')}"
    if parsed.netloc == "raw.githubusercontent.com":
        parts = parsed.path.strip("/").split("/")
        if len(parts) >= 4 and parts[0] == "hermitdave" and parts[1] == "FrequencyWords":
            return "https://github.com/hermitdave/FrequencyWords/blob/" + "/".join(parts[2:])
    return url


def make_source(name, url, retrieved_at, label=None):
    return {"name": name, "url": url, "retrieved_at": retrieved_at, "label": label or name}
