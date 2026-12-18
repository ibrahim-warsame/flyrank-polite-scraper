"""The polite scraper: Books to Scrape, first three catalogue pages, 60 books.

Run from the repo root:
    python src/main.py                 normal run
    python src/main.py --broken-url    also add one made-up book URL, to prove a bad page cannot kill the run
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone

from clean import normalize, validate
from fetch import FetchError, PoliteFetcher
from parse import parse_book, parse_catalogue, unique
from store import OUTPUT_DIR, save_books, save_errors

START_URL = "https://books.toscrape.com/index.html"
MAX_CATALOGUE_PAGES = 3  # the agreed scope: first three catalogue pages only
FAKE_BOOK_URL = "https://books.toscrape.com/catalogue/this-book-does-not-exist_99999/index.html"


def discover(fetcher: PoliteFetcher, failures: list[dict]) -> tuple[list[tuple[str, str]], int]:
    """Follow the catalogue's own "next" links for three pages.

    Returns (book_url, catalogue_page_url) pairs, so every book remembers where it was found.
    """
    found: list[tuple[str, str]] = []
    page_url: str | None = START_URL
    pages = 0
    while page_url and pages < MAX_CATALOGUE_PAGES:
        try:
            links, next_url = parse_catalogue(fetcher.get(page_url), page_url)
        except FetchError as exc:
            failures.append({"url": page_url, "stage": "catalogue", "reason": exc.reason})
            break  # without this page we cannot know where the next one is
        found.extend((link, page_url) for link in links)
        pages += 1
        page_url = next_url  # the site tells us where page 2 and 3 are
    print(f"catalogue_pages={pages}, discovered={len(found)}, unique_urls={len(unique([u for u, _ in found]))}")
    return found, pages


def extract(fetcher: PoliteFetcher, found: list[tuple[str, str]], failures: list[dict]) -> list[dict]:
    """Open every book page once. One broken page is logged and skipped, never fatal."""
    records = []
    for book_url in unique([u for u, _ in found]):
        source_page = next(p for u, p in found if u == book_url)
        try:
            html = fetcher.get(book_url)
            records.append(parse_book(html, book_url, source_page, fetcher.fetched_at(book_url)))
        except FetchError as exc:
            print(f"SKIP      {exc.reason}  {book_url}")
            failures.append({"url": book_url, "stage": "detail", "reason": exc.reason})
        except ValueError as exc:  # the page arrived but its HTML is not a product page
            print(f"SKIP      {exc}  {book_url}")
            failures.append({"url": book_url, "stage": "parse", "reason": str(exc)})
    print(f"detail_pages={len(records)}")
    return records


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # so "£" prints on Windows consoles too
    parser = argparse.ArgumentParser(description="Polite scraper for books.toscrape.com")
    parser.add_argument("--broken-url", action="store_true", help="add one made-up book URL on purpose")
    args = parser.parse_args()
    started = datetime.now(timezone.utc)
    clock = time.monotonic()

    fetcher = PoliteFetcher()
    failures: list[dict] = []
    found, pages = discover(fetcher, failures)
    if args.broken_url:
        found.append((FAKE_BOOK_URL, "added on purpose by --broken-url"))
    records = extract(fetcher, found, failures)

    good, errors = [], []
    for raw in records:
        book, reason = validate(normalize(raw))
        if book:
            good.append(book.model_dump())
        else:
            errors.append({"product_url": raw.get("product_url"), "reason": reason, "record": raw})
    total = save_books(good)
    save_errors(errors)

    report = {
        "started_at": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "duration_seconds": round(time.monotonic() - clock, 2),
        "catalogue_pages": pages,
        "book_urls_discovered": len(unique([u for u, _ in found])),
        "pages_fetched": fetcher.fetched,
        "cache_hits": fetcher.cache_hits,
        "valid_records": len(good),
        "invalid_records": len(errors),
        "failed_pages": len(failures),
        "failures": failures,
        "books_json_records": total,
    }
    (OUTPUT_DIR / "run-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "failures"}))


if __name__ == "__main__":
    main()
