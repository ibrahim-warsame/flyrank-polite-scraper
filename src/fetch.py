"""Polite fetching: identify yourself, time out, go slowly, and read from the cache first."""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

USER_AGENT = "FlyRankInternship-A9/1.0 (+https://github.com/ibrahim-warsame/flyrank-polite-scraper)"
TIMEOUT_SECONDS = 10  # never wait forever
MIN_DELAY_SECONDS = 0.5  # at least half a second between real requests
RETRY_WAIT_SECONDS = 2  # pause before the single retry

CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"


class FetchError(Exception):
    """A page that did not arrive as a 200 response."""

    def __init__(self, url: str, reason: str, status: int | None = None):
        super().__init__(f"{reason}: {url}")
        self.url = url
        self.reason = reason
        self.status = status


def cache_name(url: str) -> str:
    """Turn a URL into a readable, unique cache file name.

    https://books.toscrape.com/index.html                        -> catalogue-page-1.html
    https://books.toscrape.com/catalogue/page-2.html             -> catalogue-page-2.html
    https://books.toscrape.com/catalogue/a-light_1000/index.html -> book-a-light_1000.html
    """
    path = urlparse(url).path
    if path in ("", "/", "/index.html"):
        return "catalogue-page-1.html"
    page = re.fullmatch(r"/catalogue/page-(\d+)\.html", path)
    if page:
        return f"catalogue-page-{page.group(1)}.html"
    book = re.fullmatch(r"/catalogue/([^/]+)/index\.html", path)
    if book:
        return f"book-{book.group(1)}.html"
    return re.sub(r"[^A-Za-z0-9._-]+", "_", path.strip("/")) or "page.html"


class PoliteFetcher:
    def __init__(self, cache_dir: Path = CACHE_DIR, verbose: bool = True):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.verbose = verbose
        self._last_request = 0.0
        self.fetched = 0  # real requests that returned 200
        self.cache_hits = 0

    def _wait_turn(self) -> None:
        wait = MIN_DELAY_SECONDS - (time.monotonic() - self._last_request)
        if wait > 0:
            time.sleep(wait)
        self._last_request = time.monotonic()

    def get(self, url: str) -> str:
        """Return the HTML of `url`, from the cache when we already have it."""
        cached = self.cache_dir / cache_name(url)
        if cached.exists():
            html = cached.read_text(encoding="utf-8")
            self.cache_hits += 1
            self._log("CACHE HIT", url, len(html))
            return html

        try:
            response = self._request(url)
        except FetchError as first:
            # Retry once, and only for problems that might be gone a moment later:
            # a timeout or a server error (5xx). A 404 will still be missing and a 403
            # is the site saying no, so asking again would only make us a pest.
            if not (first.reason == "timeout" or (first.status or 0) >= 500):
                raise
            self._log("RETRY", url, 0)
            time.sleep(RETRY_WAIT_SECONDS)
            response = self._request(url)

        response.encoding = "utf-8"  # the site is UTF-8; requests guesses ISO-8859-1 and breaks "£"
        html = response.text
        cached.write_text(html, encoding="utf-8")
        self.fetched += 1
        self._log("FETCH", url, len(html))
        return html

    def _request(self, url: str) -> requests.Response:
        self._wait_turn()  # cached pages never touch the network, so they need no delay
        try:
            response = self.session.get(url, timeout=TIMEOUT_SECONDS)
        except requests.Timeout as exc:
            raise FetchError(url, "timeout") from exc
        except requests.RequestException as exc:
            raise FetchError(url, f"network error ({exc.__class__.__name__})") from exc
        if response.status_code != 200:  # only 200 means "here is your page"
            raise FetchError(url, f"HTTP {response.status_code}", response.status_code)
        return response

    def fetched_at(self, url: str) -> str:
        """When the saved copy of `url` was downloaded (UTC, ISO 8601): the provenance timestamp."""
        mtime = (self.cache_dir / cache_name(url)).stat().st_mtime
        return datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _log(self, kind: str, url: str, size: int) -> None:
        if self.verbose:
            print(f"{kind:<9} {size:>7,} bytes  {url}")
