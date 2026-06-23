from src.agentic_blog_studio.source_research import (
    extract_source_from_html,
    format_research_report,
    is_supported_url,
)


def test_is_supported_url_accepts_http_and_https():
    assert is_supported_url("https://example.com/article")
    assert is_supported_url("http://example.com/article")
    assert not is_supported_url("ftp://example.com/file")
    assert not is_supported_url("not-a-url")


def test_extract_source_from_html_collects_title_description_and_text():
    html = """
    <html>
      <head>
        <title>Local AI Agents</title>
        <meta name="description" content="A practical guide to local AI agents." />
      </head>
      <body>
        <nav>This should be removed because it is navigation.</nav>
        <p>This paragraph is long enough to be included in the extracted source research text.</p>
        <p>Another useful paragraph about building local AI systems with a human review step.</p>
      </body>
    </html>
    """

    result = extract_source_from_html("https://example.com/local-ai", html)

    assert result["title"] == "Local AI Agents"
    assert result["description"] == "A practical guide to local AI agents."
    assert "human review step" in result["excerpt"]
    assert result["status"] == "extracted"


def test_format_research_report_handles_empty_list():
    assert "No source URLs provided" in format_research_report([])


def test_format_research_report_includes_source_details():
    report = format_research_report(
        [
            {
                "title": "Example Source",
                "url": "https://example.com",
                "description": "Example description",
                "excerpt": "Example extracted text.",
                "status": "extracted",
                "error_message": "",
            }
        ]
    )

    assert "Example Source" in report
    assert "https://example.com" in report
    assert "Example extracted text" in report
