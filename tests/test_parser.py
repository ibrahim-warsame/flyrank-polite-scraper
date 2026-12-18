"""Parser tests on saved fixtures: no network needed.

Run from the repo root:  python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from clean import normalize, parse_availability, price_to_number, validate  # noqa: E402
from parse import parse_book, parse_catalogue, unique  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
BOOK_URL = "https://books.toscrape.com/catalogue/the-whitespace-book_42/index.html"
PAGE_URL = "https://books.toscrape.com/catalogue/page-2.html"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class PriceTests(unittest.TestCase):
    def test_pound_text_becomes_a_number(self):
        self.assertEqual(price_to_number("£51.77"), 51.77)
        self.assertEqual(price_to_number("  £12.50 "), 12.5)

    def test_no_number_gives_none(self):
        self.assertIsNone(price_to_number("free"))
        self.assertIsNone(price_to_number(None))


class UrlTests(unittest.TestCase):
    def test_relative_links_become_absolute(self):
        links, next_url = parse_catalogue(fixture("catalogue-mini.html"), PAGE_URL)
        self.assertEqual(links[0], "https://books.toscrape.com/catalogue/a-book_1/index.html")
        self.assertEqual(links[1], "https://books.toscrape.com/catalogue/b-book_2/index.html")
        self.assertEqual(next_url, "https://books.toscrape.com/catalogue/page-3.html")

    def test_duplicate_urls_count_once(self):
        links, _ = parse_catalogue(fixture("catalogue-mini.html"), PAGE_URL)
        self.assertEqual(len(links), 3)
        self.assertEqual(len(unique(links)), 2)


class BookPageTests(unittest.TestCase):
    def setUp(self):
        self.raw = parse_book(fixture("book-no-description.html"), BOOK_URL, PAGE_URL, "2026-12-18T10:00:00Z")

    def test_missing_description_is_null_not_invented(self):
        self.assertIsNone(self.raw["description"])
        self.assertEqual(len(self.raw), 8)  # all eight keys, even when one is empty

    def test_extra_whitespace_is_collapsed(self):
        self.assertEqual(self.raw["title"], "The Whitespace Book")
        self.assertEqual(self.raw["availability_text"], "In stock (3 available)")

    def test_price_comes_from_the_product_area_only(self):
        self.assertEqual(self.raw["price_text"], "£12.50")  # not the £99.99 in the sidebar

    def test_clean_record_passes_the_schema(self):
        book, reason = validate(normalize(self.raw))
        self.assertIsNone(reason)
        self.assertEqual((book.price_gbp, book.rating, book.stock_count), (12.5, 5, 3))

    def test_malformed_page_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_book(fixture("malformed.html"), BOOK_URL, PAGE_URL, "2026-12-18T10:00:00Z")


class SchemaTests(unittest.TestCase):
    def test_bad_record_is_rejected_with_a_reason(self):
        raw = parse_book(fixture("book-no-description.html"), BOOK_URL, PAGE_URL, "2026-12-18T10:00:00Z")
        raw["price_text"] = "call us"
        book, reason = validate(normalize(raw))
        self.assertIsNone(book)
        self.assertIn("price_gbp", reason)

    def test_availability_parsing(self):
        self.assertEqual(parse_availability("In stock (22 available)"), (True, 22))
        self.assertEqual(parse_availability("Out of stock"), (False, 0))


if __name__ == "__main__":
    unittest.main()
