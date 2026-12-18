"""Storage: write good records to books.json (idempotently) and bad ones to errors.json."""
from __future__ import annotations

import json
from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"


def save_books(books: list[dict], path: Path = OUTPUT_DIR / "books.json") -> int:
    """Upsert by canonical URL: a rerun updates records, it never duplicates them."""
    path.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[str, dict] = {}
    if path.exists():
        existing = {b["product_url"]: b for b in json.loads(path.read_text(encoding="utf-8"))}
    for book in books:
        existing[book["product_url"]] = book  # same URL -> same record, replaced in place
    path.write_text(json.dumps(list(existing.values()), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(existing)


def save_errors(errors: list[dict], path: Path = OUTPUT_DIR / "errors.json") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(errors, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
