"""SQLite-backed dedup store.

We commit the .db file back to the repo from GitHub Actions, so state
persists across runs without needing any external database.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone


SCHEMA = """
CREATE TABLE IF NOT EXISTS seen (
    id           TEXT PRIMARY KEY,    -- "<source>:<external_id>"
    source       TEXT NOT NULL,
    url          TEXT,
    title        TEXT,
    first_seen   TEXT NOT NULL,       -- ISO8601 UTC
    sent         INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_seen_source ON seen(source);
CREATE INDEX IF NOT EXISTS idx_seen_first_seen ON seen(first_seen);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def _conn(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        yield conn
        conn.commit()
    finally:
        conn.close()


def init(db_path: str) -> None:
    with _conn(db_path) as c:
        c.executescript(SCHEMA)


def is_seen(db_path: str, item_id: str) -> bool:
    with _conn(db_path) as c:
        cur = c.execute("SELECT 1 FROM seen WHERE id = ? LIMIT 1", (item_id,))
        return cur.fetchone() is not None


def mark_seen(db_path: str, item_id: str, source: str, url: str, title: str, sent: bool) -> None:
    with _conn(db_path) as c:
        c.execute(
            """
            INSERT OR IGNORE INTO seen (id, source, url, title, first_seen, sent)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (item_id, source, url, title, _now(), 1 if sent else 0),
        )


def stats(db_path: str) -> dict:
    with _conn(db_path) as c:
        total = c.execute("SELECT COUNT(*) FROM seen").fetchone()[0]
        sent = c.execute("SELECT COUNT(*) FROM seen WHERE sent = 1").fetchone()[0]
        return {"total": total, "sent": sent}
