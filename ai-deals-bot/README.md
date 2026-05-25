# ai-deals-bot

Personal aggregator for **free AI tools, free credits, free trials, and AI-related deals**, delivered to your Telegram.

- Runs every 2 hours on **GitHub Actions** (free).
- Pulls from **Reddit, Hacker News, Product Hunt, RSS** (no scraping, all free APIs/feeds).
- **Gemini Flash** filters out noise and tags each item.
- Sends keepers to your **Telegram** chat.
- State (already-seen items) lives in a SQLite file committed back to the repo. Zero infra.

## Architecture

```
GitHub Actions (cron, every 2h)
        │
        ▼
   collectors/  ──▶  storage.is_seen?  ──▶  classifier (Gemini)  ──▶  notifier (Telegram)
   reddit                                       │
   hackernews                                   ▼
   producthunt                            storage.mark_seen
   rss
```

## One-time setup (~10 minutes)

You need three free API credentials. None require a credit card.

### 1. Telegram bot

1. On Telegram, message `@BotFather` and run `/newbot`. Pick any name.
2. Copy the **bot token** it gives you.
3. Send any message (e.g. `hi`) to your new bot.
4. Open `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser. Find `"chat":{"id": 12345...}`. That number is your **chat id**.

### 2. Gemini API key

- Go to <https://aistudio.google.com/>, click **Get API key**, create one. Free tier is plenty.

### 3. Reddit API

- <https://www.reddit.com/prefs/apps> -> **create another app** -> select **script**.
- Name: anything. Redirect URI: `http://localhost:8080`.
- After creating, **client ID** is the short string under the app name; **secret** is the longer one labelled `secret`.

### 4. Add the secrets to your repo

In GitHub: **Settings -> Secrets and variables -> Actions -> New repository secret**. Add all of:

| Secret | Value |
|---|---|
| `TELEGRAM_BOT_TOKEN` | from step 1 |
| `TELEGRAM_CHAT_ID` | from step 1 |
| `GEMINI_API_KEY` | from step 2 |
| `REDDIT_CLIENT_ID` | from step 3 |
| `REDDIT_CLIENT_SECRET` | from step 3 |

That's it. The workflow is already enabled; it will run on the next 2-hour boundary, or you can trigger it manually from the **Actions** tab -> **ai-deals-bot** -> **Run workflow**.

## Local development

```bash
cd ai-deals-bot
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # then fill it in
DRY_RUN=true python main.py   # safe: prints what would be sent
```

## Tweaking sources

Edit [`config.py`](./config.py):

- `SUBREDDITS` — subreddits to monitor.
- `HN_QUERIES` — Hacker News search queries.
- `RSS_FEEDS` — any RSS feed URL.

## Cost

- GitHub Actions: free tier covers ~360 runs/month for a private repo at 2-hour cadence (well under the 2000 min/mo limit).
- Gemini Flash free tier: 1500 requests/day, far more than this needs.
- Reddit, HN, Product Hunt RSS: free.
- **Total: $0/month.**

## Future ideas

- Add Twitter/Instagram via Apify when you want them (a `collectors/apify.py` slot is the right place).
- Parse newsletter emails (TLDR AI, Ben's Bites) over IMAP — high-signal source.
- Add a `/digest` Telegram command that returns the last 24h of kept items in one message.
