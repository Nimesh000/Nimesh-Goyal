"""Hacker News collector via the public Algolia search API. No auth needed."""

from __future__ import annotations

import logging
from typing import Iterable

import requests

from config import HN_QUERIES, MAX_ITEMS_PER_SOURCE

log = logging.getLogger(__name__)

ALGOLIA_URL = "https://hn.algolia.com/api/v1/search_by_date"


def collect() -> Iterable[dict]:
    items: list[dict] = []

    for query in HN_QUERIES:
        try:
            r = requests.get(
                ALGOLIA_URL,
                params={
                    "query": query,
                    "tags": "story",
                    "hitsPerPage": MAX_ITEMS_PER_SOURCE,
                },
                timeout=15,
            )
            r.raise_for_status()
            for hit in r.json().get("hits", []):
                obj_id = hit.get("objectID")
                if not obj_id:
                    continue
                items.append(
                    {
                        "id": f"hackernews:{obj_id}",
                        "source": "hackernews",
                        "title": hit.get("title") or hit.get("story_title") or "",
                        "url": hit.get("url")
                        or f"https://news.ycombinator.com/item?id={obj_id}",
                        "text": (hit.get("story_text") or "")[:2000],
                    }
                )
        except Exception as e:  # noqa: BLE001
            log.warning("HN query %r failed: %s", query, e)

    log.info("HN collected %d items", len(items))
    return items
