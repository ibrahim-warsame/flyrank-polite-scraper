"""Extraction: read the parts of a page we need, and nothing else."""
from __future__ import annotations

from urllib.parse import urljoin

from bs4 import BeautifulSoup


def parse_catalogue(html: str, page_url: str) -> tuple[list[str], str | None]:
    """Return (absolute book URLs on this page, absolute URL of the next page or None)."""
    soup = BeautifulSoup(html, "html.parser")
    # Each book on a catalogue page is an <article class="product_pod"> with its title link in <h3>
    links = [urljoin(page_url, a["href"]) for a in soup.select("article.product_pod h3 a[href]")]
    next_link = soup.select_one("ul.pager li.next a[href]")
    return links, urljoin(page_url, next_link["href"]) if next_link else None


def _text(node) -> str | None:
    return " ".join(node.get_text(" ").split()) if node else None


def parse_book(html: str, product_url: str, source_page: str, fetched_at: str) -> dict:
    """Return the raw record for one book page: eight keys, raw text, no cleaning yet."""
    soup = BeautifulSoup(html, "html.parser")
    # Aim at the product area, not the whole page: "the first price on the page" breaks
    # the day the page grows a "you may also like" box with its own prices.
    main = soup.select_one("article.product_page div.product_main")
    if main is None:
        raise ValueError("no product area (div.product_main) on the page")

    rating = main.select_one("p.star-rating")
    rating_text = next((c for c in rating.get("class", []) if c != "star-rating"), None) if rating else None

    # The description is the <p> right after <div id="product_description">; some books have none.
    heading = soup.select_one("article.product_page #product_description")
    paragraph = heading.find_next_sibling("p") if heading else None

    return {
        "title": _text(main.select_one("h1")),
        "product_url": product_url,
        "price_text": _text(main.select_one("p.price_color")),
        "availability_text": _text(main.select_one("p.availability")),
        "rating_text": rating_text,
        "description": _text(paragraph),  # None when the page has no description: never invent one
        "source_page": source_page,
        "fetched_at": fetched_at,
    }


def unique(urls: list[str]) -> list[str]:
    """Drop duplicate URLs but keep the order they were found in."""
    return list(dict.fromkeys(urls))
