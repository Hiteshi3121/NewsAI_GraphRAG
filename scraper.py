"""
scraper.py
----------
Fetches news articles from NewsAPI and saves them as .txt files
directly into the input/ folder — ready for GraphRAG indexing.

NOTE: MAX_ARTICLES set to 4 per topic (20 total) for faster indexing
      on low-RAM systems. Increase to 20 once everything works.

Usage:
    python scraper.py

Setup:
    Add to .env:
        NEWS_API_KEY=your_newsapi_key
"""

import os
import re           # for cleaning up filenames
import time         # for delays between API calls
import requests     # for HTTP requests to NewsAPI
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

# ── Config ────────────────────────────────────────────────────────────────────

NEWS_API_KEY  = os.getenv("NEWS_API_KEY")
NEWS_API_URL  = "https://newsapi.org/v2/everything"

# Articles saved directly to input/ — GraphRAG reads from here
OUTPUT_DIR    = os.path.join(os.path.dirname(__file__), "input")

DAYS_BACK     = 7

# ⚠ Keep at 4 for low-RAM systems (20 articles total = ~15-20 min indexing)
# Increase to 20 once everything is working (98 articles = ~1-2 hrs)
MAX_ARTICLES  = 4

TOPICS = [
    "geopolitics",
    "artificial intelligence",
    "climate change",
    "global economy",
    "elections",
]


# ── Helper: clean article title for filename ──────────────────────────────────

def sanitize_filename(text: str) -> str:
    """
    Converts article title into a safe filename.
    Example: "U.S. Sanctions China's AI!" → "us_sanctions_chinas_ai"
    """
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)   # remove special chars
    text = re.sub(r"\s+", "_", text)        # spaces → underscores
    return text[:80]                         # cap length


# ── Step 1: Fetch articles from NewsAPI ───────────────────────────────────────

def fetch_articles(topic: str, from_date: str) -> list:
    """
    Calls NewsAPI with a topic and date range.
    Returns list of article dicts.
    """
    if not NEWS_API_KEY:
        raise ValueError("NEWS_API_KEY not found in .env")

    params = {
        "q": topic,
        "from": from_date,
        "sortBy": "relevancy",
        "language": "en",
        "pageSize": MAX_ARTICLES,
        "apiKey": NEWS_API_KEY,
    }

    response = requests.get(NEWS_API_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    if data.get("status") != "ok":
        print(f"  ⚠ API warning for '{topic}': {data.get('message')}")
        return []

    return data.get("articles", [])


# ── Step 2: Save each article as a .txt file ──────────────────────────────────

def save_article(article: dict, topic: str, index: int) -> str | None:
    """
    Saves one article as a structured .txt file.
    The Title/Source/Date header helps GraphRAG extract better metadata.
    Returns filepath if saved, None if article too short to be useful.
    """
    title   = article.get("title") or "untitled"
    source  = article.get("source", {}).get("name", "unknown")
    date    = (article.get("publishedAt") or "")[:10]
    desc    = article.get("description") or ""
    content = article.get("content") or ""

    # Combine description + content for maximum text
    body = (desc + " " + content).strip()

    # Skip stub articles with almost no content
    if len(body) < 100:
        return None

    text = f"""Title: {title}
Source: {source}
Date: {date}
Topic: {topic}

{body}
"""
    filename = f"{topic.replace(' ', '_')}_{index:03d}_{sanitize_filename(title)}.txt"
    filepath = os.path.join(OUTPUT_DIR, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(text)

    return filepath


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    from_date = (datetime.utcnow() - timedelta(days=DAYS_BACK)).strftime("%Y-%m-%d")

    print(f"\n📰 News Event Tracker — Scraper")
    print(f"   Fetching {MAX_ARTICLES} articles per topic from {from_date}")
    print(f"   Saving to: input/\n")

    total = 0
    for topic in TOPICS:
        print(f"🔍 Topic: '{topic}'")
        try:
            articles = fetch_articles(topic, from_date)
        except Exception as e:
            print(f"  ✗ Error: {e}")
            continue

        saved = sum(1 for i, a in enumerate(articles) if save_article(a, topic, i+1))
        print(f"  ✓ Saved {saved}/{len(articles)} articles")
        total += saved
        time.sleep(1)   # avoid rate limits

    print(f"\n✅ Done! {total} articles saved to input/")
    print(f"   Next: graphrag index --root .")


if __name__ == "__main__":
    main()