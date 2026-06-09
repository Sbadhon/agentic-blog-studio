from src.agentic_blog_studio.trend_finder import (
    dedupe_and_rank,
    format_topic_report,
    score_topic,
)


def test_score_topic_rewards_question_intent():
    question_score = score_topic("How do I build an AI agent locally?")
    plain_score = score_topic("Local AI agent architecture notes")

    assert question_score > plain_score


def test_dedupe_and_rank_keeps_highest_scored_duplicate():
    topics = [
        {"title": "How to use Ollama", "score": 80, "source": "A"},
        {"title": "how to use ollama", "score": 120, "source": "B"},
        {"title": "CrewAI basics", "score": 90, "source": "C"},
    ]

    result = dedupe_and_rank(topics)

    assert len(result) == 2
    assert result[0]["source"] == "B"


def test_format_topic_report_handles_empty_list():
    assert "No topics found" in format_topic_report([])


def test_format_topic_report_includes_topic_details():
    report = format_topic_report(
        [
            {
                "title": "How to build a Gradio app",
                "source": "Hacker News",
                "url": "https://example.com",
                "score": 100,
                "reason": "Example reason",
            }
        ]
    )

    assert "How to build a Gradio app" in report
    assert "Hacker News" in report
    assert "https://example.com" in report
