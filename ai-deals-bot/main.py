"""Entry point. Run via `python -m ai_deals_bot.main` or directly."""

from __future__ import annotations

import logging
import sys

from config import (
    DB_PATH,
    MAX_CLASSIFY_PER_RUN,
    required_secrets_present,
)
from collectors import collect_reddit, collect_hn, collect_ph, collect_rss
from classifier import classify
from notifier import send_many
import storage

log = logging.getLogger("ai_deals_bot")


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def run() -> int:
    _setup_logging()

    missing = required_secrets_present()
    if missing:
        log.error("Missing required env vars: %s", ", ".join(missing))
        return 2

    storage.init(DB_PATH)

    # 1. Collect from all sources. Each collector is fault-tolerant.
    log.info("Starting collection...")
    raw: list[dict] = []
    raw.extend(collect_reddit())
    raw.extend(collect_hn())
    raw.extend(collect_ph())
    raw.extend(collect_rss())
    log.info("Total raw items: %d", len(raw))

    # 2. Drop already-seen items.
    fresh = [it for it in raw if not storage.is_seen(DB_PATH, it["id"])]
    log.info("Fresh (unseen) items: %d", len(fresh))

    if not fresh:
        log.info("Nothing new this run.")
        return 0

    # 3. Cap classification batch defensively.
    to_classify = fresh[:MAX_CLASSIFY_PER_RUN]
    skipped = fresh[MAX_CLASSIFY_PER_RUN:]
    if skipped:
        log.warning("Capping classification at %d, %d will roll into next run",
                    MAX_CLASSIFY_PER_RUN, len(skipped))

    # 4. Classify with Gemini.
    kept = list(classify(to_classify))
    log.info("Items kept by classifier: %d", len(kept))

    # 5. Notify.
    sent_count = send_many(kept)
    log.info("Sent %d / %d to Telegram", sent_count, len(kept))

    # 6. Mark all classified items as seen (kept or not), so we don't reclassify them.
    #    Items that were skipped due to the cap are intentionally NOT marked seen,
    #    so they get processed in the next run.
    kept_ids = {it["id"] for it in kept}
    for it in to_classify:
        storage.mark_seen(
            DB_PATH,
            it["id"],
            it["source"],
            it.get("url", ""),
            it.get("title", ""),
            sent=it["id"] in kept_ids,
        )

    s = storage.stats(DB_PATH)
    log.info("DB stats: %d total seen, %d ever sent", s["total"], s["sent"])
    return 0


if __name__ == "__main__":
    sys.exit(run())
