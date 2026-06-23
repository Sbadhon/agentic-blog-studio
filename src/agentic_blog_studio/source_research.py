from __future__ import annotations

import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


REQUEST_TIMEOUT_SECONDS = 15
MAX_EXCERPT_CHARS = 6000
MIN_TEXT_LENGTH = 40


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def is_supported_url(url: str) -> bool:
    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def extract_source_from_html(
    url: str,
    html_content: str,
    max_chars: int = MAX_EXCERPT_CHARS,
) -> dict:
    soup = BeautifulSoup(html_content, "html.parser")

    for element in soup(["script", "style", "noscript", "svg", "form", "nav", "footer", "header"]):
        element.decompose()

    title = extract_title(soup)
    description = extract_meta_description(soup)

    text_blocks = []
    for element in soup.find_all(["p", "li"]):
        text = clean_text(element.get_text(" "))
        if len(text) >= MIN_TEXT_LENGTH:
            text_blocks.append(text)

    excerpt = clean_text("\n\n".join(text_blocks))
    if len(excerpt) > max_chars:
        excerpt = excerpt[:max_chars].rsplit(" ", 1)[0] + "..."

    return {
        "title": title or urlparse(url).netloc or "Untitled source",
        "url": url,
        "description": description,
        "excerpt": excerpt,
        "status": "extracted" if excerpt else "empty",
        "error_message": "" if excerpt else "No usable article text found.",
    }


def extract_title(soup: BeautifulSoup) -> str:
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        return clean_text(og_title["content"])

    if soup.title and soup.title.string:
        return clean_text(soup.title.string)

    h1 = soup.find("h1")
    if h1:
        return clean_text(h1.get_text(" "))

    return ""


def extract_meta_description(soup: BeautifulSoup) -> str:
    description = soup.find("meta", attrs={"name": "description"})
    if description and description.get("content"):
        return clean_text(description["content"])
    return ""


def fetch_source(url: str) -> dict:
    url = url.strip()
    if not is_supported_url(url):
        return {
            "title": "Invalid URL",
            "url": url,
            "description": "",
            "excerpt": "",
            "status": "error",
            "error_message": "Only http and https URLs are supported.",
        }

    try:
        response = requests.get(
            url,
            headers={"User-Agent": "AgenticBlogStudio/0.1 (+local research assistant)"},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        return {
            "title": "Fetch failed",
            "url": url,
            "description": "",
            "excerpt": "",
            "status": "error",
            "error_message": str(error),
        }

    return extract_source_from_html(url, response.text)


def fetch_sources_from_urls(urls_text: str, limit: int = 5) -> list[dict]:
    urls = []
    seen = set()

    for line in urls_text.splitlines():
        url = line.strip()
        if not url or url in seen:
            continue
        urls.append(url)
        seen.add(url)

    return [fetch_source(url) for url in urls[:limit]]


def format_research_report(sources: list[dict]) -> str:
    if not sources:
        return "No source URLs provided."

    lines = ["# Extracted Source Research", ""]
    for index, source in enumerate(sources, start=1):
        excerpt = source.get("excerpt", "")
        short_excerpt = excerpt[:1200] + "..." if len(excerpt) > 1200 else excerpt

        lines.extend(
            [
                f"## {index}. {source.get('title') or 'Untitled source'}",
                f"- URL: {source.get('url') or 'N/A'}",
                f"- Status: {source.get('status', 'unknown')}",
            ]
        )

        if source.get("description"):
            lines.append(f"- Description: {source['description']}")

        if source.get("error_message"):
            lines.append(f"- Error: {source['error_message']}")

        lines.extend(["", short_excerpt or "No excerpt available.", ""])

    return "\n".join(lines)
