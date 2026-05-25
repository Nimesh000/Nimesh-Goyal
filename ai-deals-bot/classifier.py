"""Gemini-based classifier.

Given a batch of items, asks Gemini to decide which ones are genuine
free credits / free trials / free AI tools / deals relevant to a developer
based in India. Returns enriched items with category and short summary.
"""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Iterable

import google.generativeai as genai

from config import GEMINI_API_KEY, GEMINI_MODEL

log = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are a strict filter for a personal AI-deals bot for a
developer based in India. You receive a JSON array of items (title, text, url).

For EACH item, decide if it is a genuine, currently-actionable opportunity in
ONE of these categories:
  - free_credits   : free API/cloud credits for AI tools, LLMs, GPUs, infra
  - free_trial     : meaningful free trial of an AI/dev tool
  - free_tool      : permanently free or open-source AI/dev tool worth knowing
  - deal           : significant discount/coupon on AI/dev tooling
  - guide          : a concrete trick/guide to access free credits or trials

REJECT (return keep=false) when the item is:
  - generic news, funding announcement, opinion, or tutorial without a freebie
  - clickbait, vague "best AI tools" listicles, or paywalled content
  - already expired or region-locked away from India where it cannot be used
  - a duplicate phrasing of something obviously already common knowledge

For India relevance: global tools usable from India count as relevant. Only
reject if the offer is clearly geo-locked to a country other than India.

Return STRICT JSON: an array of objects, one per input item, in the SAME order:
  {
    "keep": true | false,
    "category": "free_credits" | "free_trial" | "free_tool" | "deal" | "guide" | null,
    "summary": "<= 200 chars, plain text, what the deal is and how to claim",
    "confidence": 0.0 - 1.0
  }
Do not include any prose outside the JSON array.
"""


def _configure() -> None:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set")
    genai.configure(api_key=GEMINI_API_KEY)


def _extract_json_array(text: str) -> list:
    """Gemini sometimes wraps JSON in ```json fences. Strip those defensively."""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()
    # find first '[' and last ']' to be extra-safe
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON array found in response: {text[:200]}")
    return json.loads(text[start : end + 1])


def classify(items: list[dict], batch_size: int = 15) -> Iterable[dict]:
    """Yield only items the model wants to keep, with .category and .summary added."""
    if not items:
        return []
    _configure()
    model = genai.GenerativeModel(GEMINI_MODEL, system_instruction=SYSTEM_PROMPT)

    kept: list[dict] = []
    for i in range(0, len(items), batch_size):
        batch = items[i : i + batch_size]
        payload = [
            {
                "title": it.get("title", "")[:300],
                "text": it.get("text", "")[:1200],
                "url": it.get("url", ""),
            }
            for it in batch
        ]

        try:
            resp = model.generate_content(
                json.dumps(payload, ensure_ascii=False),
                generation_config={"temperature": 0.1, "response_mime_type": "application/json"},
            )
            decisions = _extract_json_array(resp.text)
        except Exception as e:  # noqa: BLE001
            log.warning("Gemini batch %d-%d failed: %s", i, i + len(batch), e)
            continue

        if len(decisions) != len(batch):
            log.warning(
                "Gemini returned %d decisions for %d items, skipping batch",
                len(decisions),
                len(batch),
            )
            continue

        for item, dec in zip(batch, decisions):
            if not isinstance(dec, dict) or not dec.get("keep"):
                continue
            kept.append(
                {
                    **item,
                    "category": dec.get("category") or "free_tool",
                    "summary": (dec.get("summary") or "").strip(),
                    "confidence": float(dec.get("confidence", 0.5)),
                }
            )

        # gentle pacing — free tier is 15 RPM
        time.sleep(1.0)

    log.info("Classifier kept %d / %d", len(kept), len(items))
    return kept
