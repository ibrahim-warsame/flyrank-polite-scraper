"""The polite scraper: Books to Scrape, first three catalogue pages, 60 books.

Run from the repo root:
    python src/main.py
"""
from fetch import PoliteFetcher
from parse import parse_catalogue, unique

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


def main() -> None:
    fetcher = PoliteFetcher()
    discover(fetcher)
    print(f"fetched={fetcher.fetched} cache_hits={fetcher.cache_hits}")


if __name__ == "__main__":
    main()
