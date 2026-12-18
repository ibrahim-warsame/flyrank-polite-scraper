# The polite scraper

FlyRank AI Internship, Backend AI Engineering track, assignment **BE-05 (A9)**.
A small Python pipeline that collects the 60 books on the first three catalogue pages of [Books to Scrape](https://books.toscrape.com), turns the messy HTML into clean, schema-checked JSON, and does it politely.

```text
fetch -> extract -> normalize -> validate -> store -> report
```

## Run it (under 5 minutes)

You need Python 3.10 or newer.

```bash
git clone https://github.com/ibrahim-warsame/flyrank-polite-scraper.git
cd flyrank-polite-scraper
pip install -r requirements.txt     # requests, beautifulsoup4, pydantic
python src/main.py
```

Output lands in `output/`: `books.json` (60 validated records), `errors.json` (records that failed the schema, with the reason) and `run-report.json` (what happened during the run).
A first run takes about 35 seconds because it waits between requests. Later runs read the saved pages from `cache/` and finish in about 3 seconds without touching the site.

| Command | What it does |
|---|---|
| `python src/main.py` | Normal run |
| `python src/main.py --broken-url` | Adds one made-up book URL on purpose, to show a broken page is skipped and reported |
| `python -m unittest discover -s tests -v` | 11 parser tests on saved HTML fixtures (no network) |

Lane: **Python**, with `requests` (HTTP), Beautiful Soup (HTML parsing) and Pydantic (schema validation).

## Target classification

| Question | Answer |
|---|---|
| Which site? | `https://books.toscrape.com`, a fictional bookstore. |
| Why this site? | It is a **sandbox built for scraping practice**. Its parent page, [toscrape.com](https://toscrape.com), describes it as a fictional bookstore that "desperately wants to be scraped", a safe place for beginners. That sentence is my permission. |
| How much? | Only the **first 3 catalogue pages** (20 books each, 60 books) plus those 60 book pages: 63 pages in total, once. |
| What data? | Per book: title, product URL, price, availability, star rating, description, plus where and when it was fetched. No personal data exists on the site. |
| robots.txt | I requested `https://books.toscrape.com/robots.txt` once (18 Dec 2026): **404 Not Found, no robots file found**. A missing file is not permission by itself; the permission comes from the site describing itself as a sandbox. |
| Why it is appropriate | It is a practice site that invites scraping, the scope is tiny and fixed, every request identifies itself and waits between calls, and nothing personal or copyrighted beyond fictional sample data is collected. |

I will not reuse this code on another site without checking its rules and terms first.

## Politeness rules

| Rule | How |
|---|---|
| Say who I am | Every request sends `User-Agent: FlyRankInternship-A9/1.0 (+https://github.com/ibrahim-warsame/flyrank-polite-scraper)`, so a site owner can find me. |
| Never wait forever | 10-second timeout on every request. |
| Go slowly | At least 0.5 s between real requests. Cached pages never touch the network, so they need no delay. |
| Ask once | Every page is saved to `cache/` the first time and read from there afterwards. Development runs cost the site nothing. |
| Only trust a 200 | Anything else is a failed fetch, never HTML to parse. |
| Retry only what might heal | One retry after 2 s for a timeout or a 5xx. Never for a 404 (asking again will not create the page) or a 403 (the site said no). |
| Stay in scope | Exactly the first 3 catalogue pages, found by following the site's own "next" link, never hard-coded. |

## The record

Raw extraction keeps eight keys per book (`title`, `product_url`, `price_text`, `availability_text`, `rating_text`, `description`, `source_page`, `fetched_at`). Normalization adds clean values **beside** the raw ones, and [`src/clean.py`](src/clean.py) checks the result against this Pydantic schema before anything is stored:

| Field | Type | Rule |
|---|---|---|
| `title` | string | required, not empty |
| `product_url` | string | absolute `https://books.toscrape.com/catalogue/.../index.html`, the record's canonical identity |
| `price_text` | string | raw, e.g. `"£51.77"` |
| `price_gbp` | number | `51.77`, greater than 0 |
| `availability_text` | string | raw, e.g. `"In stock (22 available)"` |
| `in_stock` / `stock_count` | bool / int or null | `true` / `22` |
| `rating_text` / `rating` | `"One"`…`"Five"` / 1–5 | |
| `description` | string or null | `null` when the page has none, never invented |
| `source_page` | string | the catalogue page the book was found on (provenance) |
| `fetched_at` | string | UTC time the page was downloaded (provenance) |

Unknown extra fields are rejected too (`extra="forbid"`). A record that fails goes to `errors.json` with the reason and never reaches `books.json`.

**Idempotent storage:** `books.json` is keyed by `product_url`. A rerun replaces records in place, so it holds exactly 60 records after the first run and after every rerun.

## Proof: a real run report

First run from an empty cache (`output/run-report.json`):

```json
{
  "started_at": "2026-12-18T20:34:33Z",
  "duration_seconds": 33.46,
  "catalogue_pages": 3,
  "book_urls_discovered": 60,
  "pages_fetched": 63,
  "cache_hits": 0,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0,
  "failures": [],
  "books_json_records": 60
}
```

63 pages (3 catalogue + 60 books) in 33 s, so the half-second gap held. A rerun reports `"pages_fetched": 0, "cache_hits": 63`.

With `--broken-url` the run still finishes, `books.json` still has 60 records, and the report shows `"failed_pages": 1` with the reason `HTTP 404` (no retry, because a 404 will not change).

## Why no browser

Every field I need is already in the HTML the server sends: there is no JavaScript rendering on Books to Scrape. A headless browser would download scripts, styles and images and burn CPU and memory to show me the same HTML. Plain HTTP plus a parser is faster, cheaper and kinder to the site.

## Ethics, in my own words

- If a site offers an official API or a data export, use that instead of scraping.
- Never get around logins, paywalls, CAPTCHAs or blocks. A block is an answer.
- Collect only what the job needs, at a pace the site would not notice, and say who you are.
- Respect robots.txt and the terms of service. Here the site is a sandbox that asks to be scraped, which is why this target is fine.

## One honest limitation

The scraper trusts the current page layout. If Books to Scrape renamed `div.product_main` or `p.price_color`, extraction would fail and every record would land in `errors.json`. The run would not crash and the report would show it, but nothing would fix itself. The fixtures in `tests/` catch that only for the layouts I saved.

## Project structure

```text
src/main.py     the pipeline: discover -> extract -> normalize -> validate -> store -> report
src/fetch.py    polite HTTP: user-agent, timeout, delay, cache, one retry on timeout/5xx
src/parse.py    Beautiful Soup selectors for catalogue and book pages
src/clean.py    normalization (price, availability, rating) and the Pydantic schema
src/store.py    idempotent books.json + errors.json
tests/          11 unit tests on saved HTML fixtures
output/         sample output from a real run (cache/ is git-ignored)
```
