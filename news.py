"""Fetches one finished UTC day of Guardian news and freezes it as an article pool.

python news.py --days 2026-12-08,2026-12-09     fetch (or load) pools and print a report
python news.py --days ... --rebuild             re-apply the filters to the raw cached pages
"""
import argparse
import hashlib
import html
import json
import re
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import requests

from settings import CACHE, get_key, load_config

NEWS_DIR = CACHE / "news"
TOPICS = ("sports", "entertainment", "current_affairs", "other")

# Guardian section id -> topic. Any section not listed here becomes "other".
SECTION_TOPICS = {
    "sports": ("sport", "football"),
    "entertainment": ("film", "music", "tv-and-radio", "stage", "culture"),
    "current_affairs": (
        "politics", "business", "technology", "money", "media", "law",
        "world", "uk-news", "us-news", "australia-news", "global-development",
        "society", "education", "environment", "science",
    ),
}
TOPIC_OF = {section: topic for topic, sections in SECTION_TOPICS.items() for section in sections}


def topic_of(section_id):
    return TOPIC_OF.get(section_id, "other")


# ---------- dates ----------

def require_finished_day(day, now=None):
    """Refuse a UTC day that has not ended: its news could still change."""
    now = now or datetime.now(timezone.utc)
    end = datetime.combine(date.fromisoformat(day) + timedelta(days=1), datetime.min.time(), timezone.utc)
    if now < end:
        raise ValueError(f"{day} has not ended in UTC (now {now:%Y-%m-%d %H:%M} UTC). Refusing to run.")


def utc_date(timestamp):
    return datetime.fromisoformat(timestamp).astimezone(timezone.utc).date().isoformat()


# ---------- filters ----------

def clean(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def drop_reason(item, day, min_words):
    """Why a raw Guardian item is unusable, or None if we keep it."""
    fields = item.get("fields", {})
    tags = {t["id"] for t in item.get("tags", [])}
    headline = clean(fields.get("headline"))
    kind = item.get("type")
    if utc_date(item["webPublicationDate"]) != day:
        return "wrong UTC date"
    if kind == "liveblog" or "tone/minutebyminute" in tags:
        return "live blog"
    if kind == "crossword" or item.get("sectionId") == "crosswords":
        return "crossword"
    if any("quiz" in t for t in tags) or re.search(r"\bquiz\b", headline, re.I):
        return "quiz"
    if kind == "gallery" or "type/gallery" in tags:
        return "gallery"
    if "tone/advertisement-features" in tags:
        return "paid advert"
    if item.get("sectionId") == "gnm-press-office" or headline.lower().startswith("corrections and clarifications"):
        return "Guardian notice"
    if kind != "article":
        return f"not an article ({kind})"
    if not headline or len(clean(fields.get("bodyText")).split()) < min_words:
        return f"under {min_words} words"
    return None


def to_article(item):
    body = clean(item["fields"]["bodyText"])
    return {
        "id": item["id"],
        "headline": clean(item["fields"]["headline"]),
        "body": body,
        "word_count": len(body.split()),
        "section": item["sectionId"],
        "topic": topic_of(item["sectionId"]),
        "tones": sorted(t["id"].removeprefix("tone/") for t in item["tags"] if t["id"].startswith("tone/")),
        "url": item["webUrl"],
        "published_at": item["webPublicationDate"],
        "published_date": utc_date(item["webPublicationDate"]),
    }


# ---------- fetching ----------

def fetch_raw(day, cfg):
    """Every page of the day's search results, cached to disk page by page."""
    folder = NEWS_DIR / "raw" / day
    folder.mkdir(parents=True, exist_ok=True)
    items, page, pages = [], 1, 1
    while page <= pages:
        path = folder / f"page-{page}.json"
        if path.exists():
            response = json.loads(path.read_text(encoding="utf-8"))
        else:
            response = fetch_page(day, page, cfg)
            path.write_text(json.dumps(response), encoding="utf-8")
        items += response["results"]
        pages = response["pages"]
        page += 1
    if len(items) != response["total"] or len({i["id"] for i in items}) != len(items):
        raise RuntimeError(f"{day}: expected {response['total']} unique items, got {len(items)}")
    return items


def fetch_page(day, page, cfg):
    params = {
        "from-date": day, "to-date": day, "use-date": "published", "order-by": "oldest",
        "page": page, "page-size": cfg["page_size"],
        "show-fields": "headline,bodyText,wordcount", "show-tags": "tone,type",
    }
    # The key goes in a header, so it can never appear in a URL or an error message.
    headers = {"api-key": get_key("GUARDIAN_API_KEY")}
    for attempt in range(cfg["max_retries"] + 1):
        time.sleep(cfg["seconds_between_requests"])
        r = requests.get(cfg["base_url"] + "/search", params=params, headers=headers, timeout=60)
        if r.status_code == 200:
            return r.json()["response"]
        if r.status_code != 429 and r.status_code < 500:
            break
        time.sleep(float(r.headers.get("retry-after", 5 * (attempt + 1))))
    raise RuntimeError(f"Guardian API returned HTTP {r.status_code} for {day} page {page}: {r.text[:200]}")


# ---------- frozen pool ----------

def content_hash(articles):
    text = json.dumps(articles, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pool_path(day):
    return NEWS_DIR / f"pool-{day}.json"


def build_pool(day, items, min_words):
    dropped, articles = Counter(), []
    for item in items:
        reason = drop_reason(item, day, min_words)
        if reason:
            dropped[reason] += 1
        else:
            articles.append(to_article(item))
    articles.sort(key=lambda a: a["id"])
    return {"day": day, "fetched": len(items), "dropped": dict(dropped),
            "hash": content_hash(articles), "articles": articles}


def load_pool(path):
    pool = json.loads(path.read_text(encoding="utf-8"))
    if content_hash(pool["articles"]) != pool["hash"]:
        raise RuntimeError(f"{path.name} changed after it was frozen (hash mismatch)")
    return pool


def get_pool(day, rebuild=False):
    """The frozen pool for a day. Built once, then always loaded from disk and verified."""
    require_finished_day(day)
    path = pool_path(day)
    if rebuild or not path.exists():
        cfg = load_config()["news"]
        pool = build_pool(day, fetch_raw(day, cfg), cfg["min_words"])
        path.write_text(json.dumps(pool, ensure_ascii=False), encoding="utf-8")
    return load_pool(path)


# ---------- report ----------

def report(pool):
    articles = pool["articles"]
    print(f"\n=== {pool['day']} ===")
    print(f"fetched {pool['fetched']}, dropped {sum(pool['dropped'].values())}, kept {len(articles)}")
    for reason, n in sorted(pool["dropped"].items(), key=lambda x: -x[1]):
        print(f"  dropped {n:4}  {reason}")
    print(f"pool hash {pool['hash']}")
    print(f"reloaded  {load_pool(pool_path(pool['day']))['hash']}")
    ok = all(a["body"] and a["headline"] and a["published_date"] == pool["day"] for a in articles)
    print(f"every kept article has a headline, a body and the right UTC date: {ok}")
    print(f"\n  {'topic':<16}{'kept':>5}{'avg words':>11}{'longest':>9}")
    for topic in TOPICS:
        words = [a["word_count"] for a in articles if a["topic"] == topic]
        print(f"  {topic:<16}{len(words):>5}{sum(words) / max(len(words), 1):>11.0f}{max(words, default=0):>9}")
    for topic in TOPICS:
        chosen = [a for a in articles if a["topic"] == topic]
        step = max(len(chosen) // 5, 1)  # evenly spaced, so the sample is not one section
        print(f"\n  {topic}:")
        for a in chosen[::step][:5]:
            print(f"    - {a['headline']}")
    sections = Counter(a["section"] for a in articles if a["topic"] == "other")
    print("\n  sections in 'other': " + ", ".join(f"{s} {n}" for s, n in sections.most_common()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", required=True, help="comma-separated YYYY-MM-DD")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    for d in args.days.split(","):
        report(get_pool(d, args.rebuild))
