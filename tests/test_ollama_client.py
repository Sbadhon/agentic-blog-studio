from src.agentic_blog_studio.ollama_client import generate_text, normalize_base_url


class FakeResponse:
    ok = True

    def raise_for_status(self):
        return None

    def json(self):
        return {"response": "Generated outline"}


def test_normalize_base_url_removes_trailing_slash():
    assert normalize_base_url("http://localhost:11434/") == "http://localhost:11434"


def test_generate_text_posts_non_streaming_payload(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout):
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("src.agentic_blog_studio.ollama_client.requests.post", fake_post)

    result = generate_text(
        base_url="http://localhost:11434/",
        model="llama3.2:3b",
        prompt="Create outline",
        system="System prompt",
    )

    assert result == "Generated outline"
    assert captured["url"] == "http://localhost:11434/api/generate"
    assert captured["json"]["stream"] is False
    assert captured["json"]["model"] == "llama3.2:3b"
    assert captured["json"]["system"] == "System prompt"
