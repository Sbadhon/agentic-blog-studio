import gradio as gr

from src.agentic_blog_studio.config import get_settings
from src.agentic_blog_studio.database import (
    VALID_STATUSES,
    create_article,
    create_research_source,
    format_article_history,
    format_research_history,
    init_database,
    list_articles,
    list_research_sources,
)
from src.agentic_blog_studio.source_research import (
    fetch_sources_from_urls,
    format_research_report,
)
from src.agentic_blog_studio.trend_finder import find_trending_topics, format_topic_report


settings = get_settings()
init_database(settings.database_path)


def generate_project_preview(niche: str, audience: str, goal: str) -> str:
    niche = niche.strip()
    audience = audience.strip()
    goal = goal.strip()

    if not niche:
        return "Enter a niche first."

    return f"""# Blog Production Plan

## Niche
{niche}

## Target Audience
{audience or "Not specified yet"}

## Content Goal
{goal or "Not specified yet"}

## Local Workflow
1. Find trending questions.
2. Research sources.
3. Create article outline.
4. Draft article.
5. Review and improve manually.
6. Export Markdown/HTML.
7. Post manually.

Next build step: use the Trend Discovery tab.
"""


def discover_topics(niche: str, stack_tags: str, rss_urls: str) -> str:
    niche = niche.strip()
    if not niche:
        return "Enter a niche first."

    topics = find_trending_topics(
        niche=niche,
        stack_tags=stack_tags,
        rss_urls=rss_urls,
        limit=10,
    )
    return format_topic_report(topics)


def get_article_rows(articles: list[dict] | None = None) -> list[list]:
    articles = articles if articles is not None else list_articles(settings.database_path)

    return [
        [
            article["id"],
            article["title"],
            article["status"],
            article["niche"],
            article["updated_at"],
        ]
        for article in articles
    ]


def refresh_article_views() -> tuple[str, list[list]]:
    articles = list_articles(settings.database_path)
    return format_article_history(articles), get_article_rows(articles)


def save_article_idea(
    niche: str,
    title: str,
    source_name: str,
    source_url: str,
    notes: str,
    status: str,
) -> tuple[str, str, list[list]]:
    try:
        article_id = create_article(
            database_path=settings.database_path,
            niche=niche,
            title=title,
            source_name=source_name,
            source_url=source_url,
            notes=notes,
            status=status,
        )
    except ValueError as error:
        history, rows = refresh_article_views()
        return str(error), history, rows

    history, rows = refresh_article_views()
    return f"Saved article idea. Article ID: {article_id}", history, rows


def load_article_history() -> str:
    return format_article_history(list_articles(settings.database_path))


def extract_and_save_sources(article_id_text: str, urls_text: str) -> tuple[str, str, str]:
    try:
        article_id = int(article_id_text.strip())
    except ValueError:
        return (
            "Enter a valid numeric Article ID.",
            "No research extracted.",
            format_research_history(list_research_sources(settings.database_path)),
        )

    sources = fetch_sources_from_urls(urls_text, limit=5)
    saved_count = 0

    for source in sources:
        if source.get("status") != "extracted":
            continue

        try:
            create_research_source(
                database_path=settings.database_path,
                article_id=article_id,
                title=source.get("title", ""),
                url=source.get("url", ""),
                excerpt=source.get("excerpt", ""),
                status=source.get("status", "extracted"),
                error_message=source.get("error_message", ""),
            )
            saved_count += 1
        except ValueError as error:
            return (
                str(error),
                format_research_report(sources),
                format_research_history(list_research_sources(settings.database_path)),
            )

    report = format_research_report(sources)
    history = format_research_history(
        list_research_sources(settings.database_path, article_id=article_id)
    )

    return f"Extracted {len(sources)} source(s). Saved {saved_count}.", report, history


def load_research_history(article_id_text: str) -> str:
    article_id_text = article_id_text.strip()

    if not article_id_text:
        return format_research_history(list_research_sources(settings.database_path))

    try:
        article_id = int(article_id_text)
    except ValueError:
        return "Enter a valid numeric Article ID."

    return format_research_history(
        list_research_sources(settings.database_path, article_id=article_id)
    )


with gr.Blocks(title=settings.app_name) as demo:
    gr.Markdown(f"# {settings.app_name}")
    gr.Markdown(
        "Local-only AI blog assistant. No hosting, no paid APIs, no automatic publishing."
    )

    with gr.Tab("Project Setup"):
        with gr.Row():
            niche_input = gr.Textbox(
                label="Niche",
                placeholder="Example: AI tools for software engineers",
            )
            audience_input = gr.Textbox(
                label="Audience",
                placeholder="Example: beginner to mid-level developers",
            )

        goal_input = gr.Textbox(
            label="Goal",
            placeholder="Example: educational article with affiliate/newsletter potential",
        )

        preview_button = gr.Button("Create Blog Plan")
        preview_output = gr.Markdown(label="Preview")

        preview_button.click(
            fn=generate_project_preview,
            inputs=[niche_input, audience_input, goal_input],
            outputs=preview_output,
        )

    with gr.Tab("Trend Discovery"):
        trend_niche_input = gr.Textbox(
            label="Niche / Search Query",
            value="AI tools for software engineers",
        )
        stack_tags_input = gr.Textbox(
            label="Stack Overflow Tags",
            placeholder="Example: python,ollama,gradio",
        )
        rss_urls_input = gr.Textbox(
            label="RSS Feed URLs",
            placeholder="One RSS URL per line",
            lines=5,
        )

        trend_button = gr.Button("Find Trending Topics")
        trend_output = gr.Markdown(label="Trending Topics")

        trend_button.click(
            fn=discover_topics,
            inputs=[trend_niche_input, stack_tags_input, rss_urls_input],
            outputs=trend_output,
        )

    with gr.Tab("Article Ideas"):
        gr.Markdown(
            "Save one promising topic here. Copy the topic title and source URL from Trend Discovery."
        )

        idea_niche_input = gr.Textbox(
            label="Niche",
            value="AI tools for software engineers",
        )
        idea_title_input = gr.Textbox(
            label="Article Title / Question",
            placeholder="Example: How do I build an AI agent app locally?",
        )

        with gr.Row():
            source_name_input = gr.Textbox(
                label="Source Name",
                placeholder="Example: Hacker News",
            )
            source_url_input = gr.Textbox(
                label="Source URL",
                placeholder="https://...",
            )

        idea_notes_input = gr.Textbox(
            label="Notes",
            placeholder="Why this topic may be useful, monetizable, or worth researching.",
            lines=4,
        )
        status_input = gr.Dropdown(
            label="Status",
            choices=list(VALID_STATUSES),
            value="idea",
        )

        with gr.Row():
            save_idea_button = gr.Button("Save Article Idea")
            refresh_history_button = gr.Button("Refresh History")

        save_result_output = gr.Markdown()

        article_table_output = gr.Dataframe(
            headers=["ID", "Title", "Status", "Niche", "Updated"],
            value=get_article_rows(),
            datatype=["number", "str", "str", "str", "str"],
            interactive=False,
            label="Saved Article Ideas",
        )

        article_history_output = gr.Markdown(value=load_article_history())

        save_idea_button.click(
            fn=save_article_idea,
            inputs=[
                idea_niche_input,
                idea_title_input,
                source_name_input,
                source_url_input,
                idea_notes_input,
                status_input,
            ],
            outputs=[save_result_output, article_history_output, article_table_output],
        )

        refresh_history_button.click(
            fn=refresh_article_views,
            inputs=[],
            outputs=[article_history_output, article_table_output],
        )

    with gr.Tab("Research Sources"):
        gr.Markdown(
            "Paste the saved Article ID and source URLs. The app extracts readable research notes and saves them locally."
        )

        research_article_id_input = gr.Textbox(
            label="Article ID",
            placeholder="Example: 1",
        )
        research_urls_input = gr.Textbox(
            label="Source URLs",
            placeholder="One source URL per line",
            lines=6,
        )

        with gr.Row():
            extract_sources_button = gr.Button("Extract and Save Sources")
            refresh_sources_button = gr.Button("Refresh Saved Sources")

        research_status_output = gr.Markdown()
        research_report_output = gr.Markdown(label="Extracted Research")
        research_history_output = gr.Markdown(label="Saved Research Sources")

        extract_sources_button.click(
            fn=extract_and_save_sources,
            inputs=[research_article_id_input, research_urls_input],
            outputs=[
                research_status_output,
                research_report_output,
                research_history_output,
            ],
        )

        refresh_sources_button.click(
            fn=load_research_history,
            inputs=[research_article_id_input],
            outputs=research_history_output,
        )


if __name__ == "__main__":
    demo.launch()
