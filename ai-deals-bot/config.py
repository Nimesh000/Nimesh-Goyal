"""Central configuration. Reads from environment variables.

Secrets (Telegram, Reddit, Gemini) come from env vars / GitHub Actions secrets.
Source lists (subreddits, RSS feeds) live here so they are easy to tweak.
"""

import os
from dotenv import load_dotenv

load_dotenv()


# --- Secrets (required) ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "ai-deals-bot/0.1 by personal")


# --- Tunables ---
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
DB_PATH = os.getenv("DB_PATH", "state/seen.db")
DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"

# How many items per source per run. Keep modest to stay within free tiers
# and to avoid spamming yourself when a new source is added.
MAX_ITEMS_PER_SOURCE = int(os.getenv("MAX_ITEMS_PER_SOURCE", "25"))

# Cap on items sent to Gemini per run (defensive, free tier is 1500/day).
MAX_CLASSIFY_PER_RUN = int(os.getenv("MAX_CLASSIFY_PER_RUN", "60"))


# --- Sources ---

# Subreddits worth watching for AI tools, deals, free credits, India tech.
SUBREDDITS = [
    "developersIndia",
    "IndianStartups",
    "ArtificialIntelligence",
    "ChatGPT",
    "OpenAI",
    "LocalLLaMA",
    "SideProject",
    "deals",
    "FreeAIs",
]

# Hacker News Algolia search queries (free, no auth).
HN_QUERIES = [
    "free credits",
    "free trial AI",
    "free API",
    "open source LLM",
    "AI tool free",
]

# RSS feeds: Indian tech blogs + global AI newsletters that often surface deals.
RSS_FEEDS = [
    "https://www.analyticsindiamag.com/feed/",
    "https://yourstory.com/feed",
    "https://inc42.com/feed/",
    "https://venturebeat.com/category/ai/feed/",
    "https://huggingface.co/blog/feed.xml",
    "https://openai.com/blog/rss.xml",
]


def required_secrets_present() -> list[str]:
    """Return list of missing required secret names."""
    missing = []
    for name, val in [
        ("TELEGRAM_BOT_TOKEN", TELEGRAM_BOT_TOKEN),
        ("TELEGRAM_CHAT_ID", TELEGRAM_CHAT_ID),
        ("GEMINI_API_KEY", GEMINI_API_KEY),
        ("REDDIT_CLIENT_ID", REDDIT_CLIENT_ID),
        ("REDDIT_CLIENT_SECRET", REDDIT_CLIENT_SECRET),
    ]:
        if not val:
            missing.append(name)
    return missing
