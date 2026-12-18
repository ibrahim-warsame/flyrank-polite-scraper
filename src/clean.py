"""Normalization and validation: raw strings in, checked records out."""
from __future__ import annotations

import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


class Book(BaseModel):
    """The shape of a finished record. Anything else goes to errors.json, never books.json."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    product_url: str = Field(pattern=r"^https://books\.toscrape\.com/catalogue/[^/]+/index\.html$")
    price_text: str  # raw value, kept next to the clean one
    price_gbp: float = Field(gt=0, lt=10_000)
    availability_text: str
    in_stock: bool
    stock_count: Optional[int] = Field(default=None, ge=0)
    rating_text: Literal["One", "Two", "Three", "Four", "Five"]
    rating: int = Field(ge=1, le=5)
    description: Optional[str] = None  # optional: some books have none, and we never invent one
    source_page: str = Field(pattern=r"^https://")
    fetched_at: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def price_to_number(text: str | None) -> float | None:
    """'£51.77' -> 51.77. Returns None when there is no number to find."""
    if not text:
        return None
    match = re.search(r"\d+(?:[.,]\d+)?", text.replace(",", ""))
    return float(match.group()) if match else None


def parse_availability(text: str | None) -> tuple[bool, int | None]:
    """'In stock (22 available)' -> (True, 22); 'Out of stock' -> (False, 0)."""
    if not text:
        return False, None
    if text.lower().startswith("in stock"):
        match = re.search(r"\((\d+) available\)", text)
        return True, int(match.group(1)) if match else None
    return False, 0


def normalize(raw: dict) -> dict:
    """Add clean values beside the raw ones. Never overwrites the raw text."""
    in_stock, stock_count = parse_availability(raw.get("availability_text"))
    return {
        **raw,
        "price_gbp": price_to_number(raw.get("price_text")),
        "in_stock": in_stock,
        "stock_count": stock_count,
        "rating": RATING_WORDS.get(raw.get("rating_text") or ""),
    }


def validate(record: dict) -> tuple[Book | None, str | None]:
    """Return (book, None) when the record fits the schema, or (None, reason) when it does not."""
    try:
        return Book.model_validate(record), None
    except ValidationError as exc:
        reason = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return None, reason
