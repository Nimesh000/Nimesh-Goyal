"""Generic RSS collector. One entry per (feed_url, entry_id)."""

from __future__ import annotations

import hashlib
import logging
from typing import Iterable

import feedparser

from config import RSS_FEEDS, MAX_ITEMS_PER_SOURCE

log = logging.getLogger(__name__)


def _stable_id(feed_url: str, entry: dict) -> str:
    raw = entry.get("id") or entry.get("link") or entry.get("title", "")
    if not raw:
        return ""
    h = hashlib.sha1(f"{feed_url}|{raw}".encode("utf-8")).hexdigest()[:16]
    return f"rss:{h}"


def collect() -> Iterable[dict]:
    items: list[dict] = []

    for feed_url in RSS_FEEDS:
        try:
            parsed = feedparser.parse(feed_url)
            for entry in parsed.entries[:MAX_ITEMS_PER_SOURCE]:
                uid = _stable_id(feed_url, entry)
                if not uid:
                    continue
                items.append(
                    {
                        "id": uid,
                        "source": "rss",
                        "title": entry.get("title", ""),
                        "url": entry.get("link", ""),
                        "text": (entry.get("summary", "") or "")[:2000],
                    }
                )
        except Exception as e:  # noqa: BLE001
            log.warning("RSS feed %s failed: %s", feed_url, e)

    log.info("RSS collected %d items", len(items))
    return items
