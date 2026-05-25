"""Product Hunt collector.

PH's GraphQL API requires a developer token. To keep setup zero-friction, we
fall back to their public RSS feed which works without any auth and surfaces
the daily top products — plenty for our use case.
"""

from __future__ import annotations

import logging
import time
from typing import Iterable

import feedparser

from config import MAX_ITEMS_PER_SOURCE

log = logging.getLogger(__name__)

PH_RSS = "https://www.producthunt.com/feed"


def collect() -> Iterable[dict]:
    items: list[dict] = []
    try:
        parsed = feedparser.parse(PH_RSS)
        for entry in parsed.entries[:MAX_ITEMS_PER_SOURCE]:
            uid = entry.get("id") or entry.get("link") or entry.get("title", "")
            if not uid:
                continue
            items.append(
                {
                    "id": f"producthunt:{uid}",
                    "source": "producthunt",
                    "title": entry.get("title", ""),
                    "url": entry.get("link", ""),
                    "text": (entry.get("summary", "") or "")[:2000],
                }
            )
    except Exception as e:  # noqa: BLE001
        log.warning("Product Hunt RSS failed: %s", e)

    log.info("Product Hunt collected %d items", len(items))
    # tiny pause so we don't hammer the feed if multiple collectors share infra
    time.sleep(0.2)
    return items
