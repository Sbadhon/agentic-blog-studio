import gradio as gr

from src.agentic_blog_studio.config import get_settings
from src.agentic_blog_studio.database import (
    VALID_STATUSES,
    create_article,
    format_article_history,
    init_database,
    list_articles,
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


def save_article_idea(
    niche: str,
    title: str,
    source_name: str,
    source_url: str,
    notes: str,
    status: str,
) -> tuple[str, str]:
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
        return str(error), format_article_history(list_articles(settings.database_path))

    history = format_article_history(list_articles(settings.database_path))
    return f"Saved article idea #{article_id}.", history


def load_article_history() -> str:
    return format_article_history(list_articles(settings.database_path))


with gr.Blocks(title=settings.app_name) as demo:
    gr.Markdown(f"# {settings.app_name}")
    gr.Markdown(
        "AI blog assistant."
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
            "Save one promising topic here. For now, copy the topic title and source URL from Trend Discovery."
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
            outputs=[save_result_output, article_history_output],
        )

        refresh_history_button.click(
            fn=load_article_history,
            inputs=[],
            outputs=article_history_output,
        )


if __name__ == "__main__":
    demo.launch()
