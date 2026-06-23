from __future__ import annotations

import sqlite3
from pathlib import Path


DEFAULT_STATUS = "idea"
VALID_STATUSES = ("idea", "researching", "drafting", "reviewed", "published")


def connect(database_path: Path | str) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_database(database_path: Path | str) -> None:
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    with connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                niche TEXT NOT NULL,
                title TEXT NOT NULL,
                source_name TEXT NOT NULL DEFAULT '',
                source_url TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'idea',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS research_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id INTEGER NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL,
                excerpt TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'extracted',
                error_message TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (article_id) REFERENCES articles(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS article_outlines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id INTEGER NOT NULL,
                outline_markdown TEXT NOT NULL,
                model TEXT NOT NULL DEFAULT '',
                audience TEXT NOT NULL DEFAULT '',
                goal TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (article_id) REFERENCES articles(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute(
            """
            CREATE TRIGGER IF NOT EXISTS articles_set_updated_at
            AFTER UPDATE ON articles
            BEGIN
                UPDATE articles
                SET updated_at = CURRENT_TIMESTAMP
                WHERE id = NEW.id;
            END
            """
        )


def create_article(
    database_path: Path | str,
    niche: str,
    title: str,
    source_name: str = "",
    source_url: str = "",
    notes: str = "",
    status: str = DEFAULT_STATUS,
) -> int:
    niche = niche.strip()
    title = title.strip()
    status = status.strip().lower()

    if not niche:
        raise ValueError("Niche is required.")
    if not title:
        raise ValueError("Title is required.")
    if status not in VALID_STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(VALID_STATUSES)}")

    init_database(database_path)

    with connect(database_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO articles (niche, title, source_name, source_url, notes, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (niche, title, source_name.strip(), source_url.strip(), notes.strip(), status),
        )
        return int(cursor.lastrowid)


def update_article_status(database_path: Path | str, article_id: int, status: str) -> None:
    status = status.strip().lower()
    if status not in VALID_STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(VALID_STATUSES)}")

    init_database(database_path)

    with connect(database_path) as connection:
        cursor = connection.execute(
            """
            UPDATE articles
            SET status = ?
            WHERE id = ?
            """,
            (status, article_id),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Article #{article_id} was not found.")


def list_articles(database_path: Path | str, limit: int = 20) -> list[dict]:
    init_database(database_path)

    with connect(database_path) as connection:
        rows = connection.execute(
            """
            SELECT id, niche, title, source_name, source_url, notes, status, created_at, updated_at
            FROM articles
            ORDER BY updated_at DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]


def get_article(database_path: Path | str, article_id: int) -> dict | None:
    init_database(database_path)

    with connect(database_path) as connection:
        row = connection.execute(
            """
            SELECT id, niche, title, source_name, source_url, notes, status, created_at, updated_at
            FROM articles
            WHERE id = ?
            """,
            (article_id,),
        ).fetchone()

    return dict(row) if row else None


def create_research_source(
    database_path: Path | str,
    article_id: int,
    title: str,
    url: str,
    excerpt: str = "",
    status: str = "extracted",
    error_message: str = "",
) -> int:
    if article_id <= 0:
        raise ValueError("Article ID must be a positive number.")
    if not url.strip():
        raise ValueError("Source URL is required.")

    init_database(database_path)

    if get_article(database_path, article_id) is None:
        raise ValueError(f"Article #{article_id} was not found.")

    with connect(database_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO research_sources (article_id, title, url, excerpt, status, error_message)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                article_id,
                title.strip(),
                url.strip(),
                excerpt.strip(),
                status.strip() or "extracted",
                error_message.strip(),
            ),
        )
        return int(cursor.lastrowid)


def list_research_sources(
    database_path: Path | str,
    article_id: int | None = None,
    limit: int = 20,
) -> list[dict]:
    init_database(database_path)

    with connect(database_path) as connection:
        if article_id is None:
            rows = connection.execute(
                """
                SELECT id, article_id, title, url, excerpt, status, error_message, created_at
                FROM research_sources
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, article_id, title, url, excerpt, status, error_message, created_at
                FROM research_sources
                WHERE article_id = ?
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (article_id, limit),
            ).fetchall()

    return [dict(row) for row in rows]


def create_article_outline(
    database_path: Path | str,
    article_id: int,
    outline_markdown: str,
    model: str,
    audience: str = "",
    goal: str = "",
) -> int:
    outline_markdown = outline_markdown.strip()

    if article_id <= 0:
        raise ValueError("Article ID must be a positive number.")
    if not outline_markdown:
        raise ValueError("Outline content is required.")

    init_database(database_path)

    if get_article(database_path, article_id) is None:
        raise ValueError(f"Article #{article_id} was not found.")

    with connect(database_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO article_outlines (article_id, outline_markdown, model, audience, goal)
            VALUES (?, ?, ?, ?, ?)
            """,
            (article_id, outline_markdown, model.strip(), audience.strip(), goal.strip()),
        )

    update_article_status(database_path, article_id, "drafting")
    return int(cursor.lastrowid)


def list_article_outlines(
    database_path: Path | str,
    article_id: int | None = None,
    limit: int = 10,
) -> list[dict]:
    init_database(database_path)

    with connect(database_path) as connection:
        if article_id is None:
            rows = connection.execute(
                """
                SELECT id, article_id, outline_markdown, model, audience, goal, created_at
                FROM article_outlines
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, article_id, outline_markdown, model, audience, goal, created_at
                FROM article_outlines
                WHERE article_id = ?
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (article_id, limit),
            ).fetchall()

    return [dict(row) for row in rows]


def format_article_history(articles: list[dict]) -> str:
    if not articles:
        return "No saved article ideas yet."

    lines = ["# Saved Article Ideas", ""]
    for article in articles:
        lines.extend(
            [
                f"## {article['id']}. {article['title']}",
                f"- Article ID: {article['id']}",
                f"- Status: {article['status']}",
                f"- Niche: {article['niche']}",
                f"- Source: {article['source_name'] or 'N/A'}",
                f"- URL: {article['source_url'] or 'N/A'}",
                f"- Updated: {article['updated_at']}",
                "",
            ]
        )

    return "\n".join(lines)


def format_research_history(sources: list[dict]) -> str:
    if not sources:
        return "No research sources saved yet."

    lines = ["# Saved Research Sources", ""]
    for source in sources:
        excerpt = source.get("excerpt", "")
        short_excerpt = excerpt[:500] + "..." if len(excerpt) > 500 else excerpt

        lines.extend(
            [
                f"## {source['id']}. {source.get('title') or 'Untitled source'}",
                f"- Article ID: {source['article_id']}",
                f"- Status: {source['status']}",
                f"- URL: {source['url']}",
                "",
                short_excerpt or source.get("error_message", "No excerpt available."),
                "",
            ]
        )

    return "\n".join(lines)


def format_outline_history(outlines: list[dict]) -> str:
    if not outlines:
        return "No outlines saved yet."

    lines = ["# Saved Article Outlines", ""]
    for outline in outlines:
        preview = outline["outline_markdown"][:1200]
        if len(outline["outline_markdown"]) > 1200:
            preview += "..."

        lines.extend(
            [
                f"## Outline {outline['id']} for Article {outline['article_id']}",
                f"- Model: {outline['model'] or 'N/A'}",
                f"- Created: {outline['created_at']}",
                "",
                preview,
                "",
            ]
        )

    return "\n".join(lines)
