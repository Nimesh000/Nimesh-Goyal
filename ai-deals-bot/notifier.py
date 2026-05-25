"""Telegram notifier. One message per kept item, MarkdownV2 formatted."""

from __future__ import annotations

import logging
import re
import time

import requests

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, DRY_RUN

log = logging.getLogger(__name__)

_API = "https://api.telegram.org/bot{token}/sendMessage"

CATEGORY_EMOJI = {
    "free_credits": "\U0001F4B3",  # credit card
    "free_trial":   "\U000023F1",  # stopwatch
    "free_tool":    "\U0001F6E0",  # tools
    "deal":         "\U0001F4B0",  # money bag
    "guide":        "\U0001F4D6",  # book
}


def _escape_md(text: str) -> str:
    """Escape MarkdownV2 special chars per Telegram docs."""
    if not text:
        return ""
    return re.sub(r"([_*\[\]()~`>#+\-=|{}.!\\])", r"\\\1", text)


def _format(item: dict) -> str:
    emoji = CATEGORY_EMOJI.get(item.get("category", ""), "\u2728")  # sparkles
    title = _escape_md(item.get("title", "")[:200])
    summary = _escape_md(item.get("summary", "")[:400])
    url = item.get("url", "")
    source = _escape_md(item.get("source", ""))
    category = _escape_md(item.get("category", "") or "")

    lines = [f"{emoji} *{title}*"]
    if summary:
        lines.append(summary)
    meta = f"_{source}_"
    if category:
        meta += f" \u00B7 _{category}_"
    lines.append(meta)
    if url:
        # Telegram MarkdownV2 link: [text](url) — url chars don't need escaping inside ()
        lines.append(f"[Open link]({url})")
    return "\n".join(lines)


def send(item: dict) -> bool:
    if DRY_RUN:
        log.info("[DRY_RUN] would send: %s", item.get("title", "")[:120])
        return True
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log.error("Telegram not configured, cannot send.")
        return False

    body = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": _format(item),
        "parse_mode": "MarkdownV2",
        "disable_web_page_preview": False,
    }

    try:
        r = requests.post(_API.format(token=TELEGRAM_BOT_TOKEN), json=body, timeout=15)
        if r.status_code == 200:
            return True
        log.warning("Telegram %d: %s", r.status_code, r.text[:300])
    except Exception as e:  # noqa: BLE001
        log.warning("Telegram send failed: %s", e)
    return False


def send_many(items: list[dict]) -> int:
    sent = 0
    for it in items:
        if send(it):
            sent += 1
        # Telegram allows ~30 msg/sec to different chats, but 1/sec to same chat.
        time.sleep(1.1)
    return sent
