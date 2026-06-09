import gradio as gr

from src.agentic_blog_studio.config import get_settings
from src.agentic_blog_studio.trend_finder import find_trending_topics, format_topic_report


settings = get_settings()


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


if __name__ == "__main__":
    demo.launch()
