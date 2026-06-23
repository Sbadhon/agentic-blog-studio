from src.agentic_blog_studio.database import (
    create_article,
    create_research_source,
    format_article_history,
    list_articles,
    list_research_sources,
)


def test_create_article_saves_required_fields(tmp_path):
    database_path = tmp_path / "test.db"

    article_id = create_article(
        database_path=database_path,
        niche="AI tools",
        title="How to build a local AI blog assistant",
        source_name="Manual",
        source_url="https://example.com",
        notes="Good starter topic.",
    )

    articles = list_articles(database_path)

    assert article_id == 1
    assert len(articles) == 1
    assert articles[0]["title"] == "How to build a local AI blog assistant"
    assert articles[0]["status"] == "idea"


def test_create_article_rejects_missing_title(tmp_path):
    database_path = tmp_path / "test.db"

    try:
        create_article(database_path=database_path, niche="AI tools", title="")
    except ValueError as error:
        assert "Title is required" in str(error)
    else:
        raise AssertionError("Expected ValueError for missing title")


def test_create_article_rejects_invalid_status(tmp_path):
    database_path = tmp_path / "test.db"

    try:
        create_article(
            database_path=database_path,
            niche="AI tools",
            title="Valid title",
            status="done",
        )
    except ValueError as error:
        assert "Status must be one of" in str(error)
    else:
        raise AssertionError("Expected ValueError for invalid status")


def test_format_article_history_handles_empty_list():
    assert "No saved article ideas" in format_article_history([])


def test_create_research_source_links_to_article(tmp_path):
    database_path = tmp_path / "test.db"
    article_id = create_article(database_path, niche="AI", title="How to use Ollama")

    source_id = create_research_source(
        database_path=database_path,
        article_id=article_id,
        title="Ollama docs",
        url="https://example.com/ollama",
        excerpt="Useful source excerpt.",
    )

    sources = list_research_sources(database_path, article_id=article_id)

    assert source_id == 1
    assert len(sources) == 1
    assert sources[0]["title"] == "Ollama docs"
    assert sources[0]["article_id"] == article_id


def test_create_research_source_rejects_missing_article(tmp_path):
    database_path = tmp_path / "test.db"

    try:
        create_research_source(
            database_path=database_path,
            article_id=999,
            title="Missing article source",
            url="https://example.com",
        )
    except ValueError as error:
        assert "Article #999 was not found" in str(error)
    else:
        raise AssertionError("Expected ValueError for missing article")
