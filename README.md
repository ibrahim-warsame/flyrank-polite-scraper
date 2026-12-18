# The polite scraper

FlyRank AI Internship, Backend AI Engineering track, assignment **BE-05 (A9)**.
A small Python pipeline that collects the 60 books on the first three catalogue pages of [Books to Scrape](https://books.toscrape.com), turns the messy HTML into clean, schema-checked JSON, and does it politely.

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
