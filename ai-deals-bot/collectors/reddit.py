"""Reddit collector via PRAW (read-only). Free, no rate-limit issues at this scale."""

from __future__ import annotations

import logging
from typing import Iterable

import praw

from config import (
    REDDIT_CLIENT_ID,
    REDDIT_CLIENT_SECRET,
    REDDIT_USER_AGENT,
    SUBREDDITS,
    MAX_ITEMS_PER_SOURCE,
)

log = logging.getLogger(__name__)


def _client() -> praw.Reddit:
    return praw.Reddit(
        client_id=REDDIT_CLIENT_ID,
        client_secret=REDDIT_CLIENT_SECRET,
        user_agent=REDDIT_USER_AGENT,
        check_for_async=False,
    )


def collect() -> Iterable[dict]:
    if not REDDIT_CLIENT_ID or not REDDIT_CLIENT_SECRET:
        log.warning("Reddit credentials missing, skipping reddit collector.")
        return []

    reddit = _client()
    items: list[dict] = []

    for sub_name in SUBREDDITS:
        try:
            sub = reddit.subreddit(sub_name)
            for post in sub.new(limit=MAX_ITEMS_PER_SOURCE):
                items.append(
                    {
                        "id": f"reddit:{post.id}",
                        "source": "reddit",
                        "title": post.title or "",
                        "url": f"https://reddit.com{post.permalink}",
                        "text": (post.selftext or "")[:2000],
                    }
                )
        except Exception as e:  # noqa: BLE001 — collectors must never crash the run
            log.warning("Reddit subreddit %s failed: %s", sub_name, e)

    log.info("Reddit collected %d items", len(items))
    return items
