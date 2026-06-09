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


def format_article_history(articles: list[dict]) -> str:
    if not articles:
        return "No saved article ideas yet."

    lines = ["# Saved Article Ideas", ""]
    for article in articles:
        lines.extend(
            [
                f"## {article['id']}. {article['title']}",
                f"- Status: {article['status']}",
                f"- Niche: {article['niche']}",
                f"- Source: {article['source_name'] or 'N/A'}",
                f"- URL: {article['source_url'] or 'N/A'}",
                f"- Updated: {article['updated_at']}",
                "",
            ]
        )

    return "\n".join(lines)
