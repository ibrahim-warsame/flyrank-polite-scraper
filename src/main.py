"""The polite scraper: Books to Scrape, first three catalogue pages, 60 books.

Run from the repo root:
    python src/main.py
"""
from fetch import PoliteFetcher

START_URL = "https://books.toscrape.com/index.html"


def main() -> None:
    fetcher = PoliteFetcher()
    fetcher.get(START_URL)
    print(f"fetched={fetcher.fetched} cache_hits={fetcher.cache_hits}")


if __name__ == "__main__":
    main()
