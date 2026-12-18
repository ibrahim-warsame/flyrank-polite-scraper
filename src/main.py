"""The polite scraper: Books to Scrape, first three catalogue pages, 60 books.

Run from the repo root:
    python src/main.py
"""
import json
import sys

from clean import normalize, validate
from fetch import PoliteFetcher
from parse import parse_book, parse_catalogue, unique
from store import save_books, save_errors

START_URL = "https://books.toscrape.com/index.html"
MAX_CATALOGUE_PAGES = 3  # the agreed scope: first three catalogue pages only


def discover(fetcher: PoliteFetcher) -> list[tuple[str, str]]:
    """Follow the catalogue's own "next" links for three pages.

    Returns (book_url, catalogue_page_url) pairs, so every book remembers where it was found.
    """
    found: list[tuple[str, str]] = []
    page_url: str | None = START_URL
    pages = 0
    while page_url and pages < MAX_CATALOGUE_PAGES:
        links, next_url = parse_catalogue(fetcher.get(page_url), page_url)
        found.extend((link, page_url) for link in links)
        pages += 1
        page_url = next_url  # the site tells us where page 2 and 3 are
    print(f"catalogue_pages={pages}, discovered={len(found)}, unique_urls={len(unique([u for u, _ in found]))}")
    return found


def extract(fetcher: PoliteFetcher, found: list[tuple[str, str]]) -> list[dict]:
    """Open every book page once and keep its raw record."""
    seen: set[str] = set()
    records = []
    for book_url, source_page in found:
        if book_url in seen:
            continue
        seen.add(book_url)
        html = fetcher.get(book_url)
        records.append(parse_book(html, book_url, source_page, fetcher.fetched_at(book_url)))
    print(f"detail_pages={len(records)}")
    return records


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # so "£" prints on Windows consoles too
    fetcher = PoliteFetcher()
    found = discover(fetcher)
    records = extract(fetcher, found)

    good, errors = [], []
    for raw in records:
        book, reason = validate(normalize(raw))
        if book:
            good.append(book.model_dump())
        else:
            errors.append({"product_url": raw.get("product_url"), "reason": reason, "record": raw})
    total = save_books(good)
    save_errors(errors)
    print(f"valid={len(good)} invalid={len(errors)} books.json={total} records")
    print(f"fetched={fetcher.fetched} cache_hits={fetcher.cache_hits}")


if __name__ == "__main__":
    main()
