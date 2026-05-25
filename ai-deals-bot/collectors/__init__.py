"""Collectors fetch raw items from sources and return a uniform Item dict.

Item shape:
{
    "id":     str,    # globally unique, "<source>:<external_id>"
    "source": str,    # e.g. "reddit", "hackernews", "producthunt", "rss"
    "title":  str,
    "url":    str,
    "text":   str,    # body / description / selftext (may be empty)
}
"""

from .reddit import collect as collect_reddit
from .hackernews import collect as collect_hn
from .producthunt import collect as collect_ph
from .rss import collect as collect_rss

__all__ = ["collect_reddit", "collect_hn", "collect_ph", "collect_rss"]
