from __future__ import annotations

import html
from urllib.parse import urlparse

import requests

try:
    import feedparser
except ImportError:  # Keeps non-RSS functionality usable if feedparser is missing.
    feedparser = None


REQUEST_TIMEOUT_SECONDS = 12
QUESTION_WORDS = ("how", "what", "why", "should", "can", "best", "vs", "using")


def score_topic(title: str, points: int = 0, comments: int = 0) -> int:
    normalized_title = title.lower()
    intent_score = 20 if any(word in normalized_title for word in QUESTION_WORDS) else 0
    engagement_score = min(points, 100) + min(comments * 2, 80)
    return 50 + intent_score + engagement_score


def find_hacker_news_topics(query: str, limit: int = 5) -> list[dict]:
    if not query.strip():
        return []

    response = requests.get(
        "https://hn.algolia.com/api/v1/search",
        params={"query": query, "tags": "story", "hitsPerPage": limit},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()

    topics = []
    for hit in response.json().get("hits", []):
        title = hit.get("title") or hit.get("story_title") or "Untitled Hacker News story"
        url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
        points = int(hit.get("points") or 0)
        comments = int(hit.get("num_comments") or 0)

        topics.append(
            {
                "title": title,
                "source": "Hacker News",
                "url": url,
                "score": score_topic(title, points, comments),
                "reason": f"{points} points, {comments} comments",
            }
        )

    return topics


def find_stack_exchange_topics(tags: str, site: str = "stackoverflow", limit: int = 5) -> list[dict]:
    cleaned_tags = ";".join(tag.strip().lower() for tag in tags.split(",") if tag.strip())
    if not cleaned_tags:
        return []

    response = requests.get(
        "https://api.stackexchange.com/2.3/questions",
        params={
            "order": "desc",
            "sort": "activity",
            "site": site,
            "tagged": cleaned_tags,
            "pagesize": limit,
        },
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()

    topics = []
    for item in response.json().get("items", []):
        title = html.unescape(item.get("title", "Untitled Stack Exchange question"))
        score = int(item.get("score") or 0)
        answers = int(item.get("answer_count") or 0)

        topics.append(
            {
                "title": title,
                "source": f"Stack Exchange/{site}",
                "url": item.get("link", ""),
                "score": score_topic(title, score, answers),
                "reason": f"{score} votes, {answers} answers",
            }
        )

    return topics


def find_rss_topics(feed_urls: str, limit_per_feed: int = 5) -> list[dict]:
    if feedparser is None:
        return []

    topics = []
    urls = [url.strip() for url in feed_urls.splitlines() if url.strip()]

    for feed_url in urls:
        parsed = feedparser.parse(feed_url)
        source = parsed.feed.get("title") or urlparse(feed_url).netloc or "RSS feed"

        for entry in parsed.entries[:limit_per_feed]:
            title = entry.get("title", "Untitled RSS item")
            link = entry.get("link", feed_url)
            topics.append(
                {
                    "title": title,
                    "source": source,
                    "url": link,
                    "score": score_topic(title),
                    "reason": "Recent RSS item",
                }
            )

    return topics


def find_trending_topics(niche: str, stack_tags: str = "", rss_urls: str = "", limit: int = 10) -> list[dict]:
    topics = []

    for finder in (
        lambda: find_hacker_news_topics(niche, limit=5),
        lambda: find_stack_exchange_topics(stack_tags, limit=5),
        lambda: find_rss_topics(rss_urls, limit_per_feed=3),
    ):
        try:
            topics.extend(finder())
        except requests.RequestException as error:
            topics.append(
                {
                    "title": "Source unavailable",
                    "source": "System",
                    "url": "",
                    "score": 0,
                    "reason": str(error),
                }
            )

    return dedupe_and_rank(topics)[:limit]


def dedupe_and_rank(topics: list[dict]) -> list[dict]:
    unique = {}

    for topic in topics:
        title = topic.get("title", "").strip()
        if not title:
            continue

        key = title.lower()
        if key not in unique or topic.get("score", 0) > unique[key].get("score", 0):
            unique[key] = topic

    return sorted(unique.values(), key=lambda item: item.get("score", 0), reverse=True)


def format_topic_report(topics: list[dict]) -> str:
    if not topics:
        return "No topics found yet. Try a broader niche or add RSS feeds."

    lines = ["# Trending Topic Ideas", ""]
    for index, topic in enumerate(topics, start=1):
        lines.extend(
            [
                f"## {index}. {topic.get('title', 'Untitled')}",
                f"- Source: {topic.get('source', 'Unknown')}",
                f"- Score: {topic.get('score', 0)}",
                f"- Why it may work: {topic.get('reason', 'No reason provided')}",
                f"- URL: {topic.get('url') or 'N/A'}",
                "",
            ]
        )

    return "\n".join(lines)
