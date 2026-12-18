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


def unique(urls: list[str]) -> list[str]:
    """Drop duplicate URLs but keep the order they were found in."""
    return list(dict.fromkeys(urls))
