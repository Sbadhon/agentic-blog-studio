from __future__ import annotations

import requests


DEFAULT_TIMEOUT_SECONDS = 120


class OllamaConnectionError(RuntimeError):
    pass


def normalize_base_url(base_url: str) -> str:
    return base_url.strip().rstrip("/")


def is_ollama_available(base_url: str) -> bool:
    try:
        response = requests.get(
            f"{normalize_base_url(base_url)}/api/tags",
            timeout=5,
        )
        return response.ok
    except requests.RequestException:
        return False


def list_ollama_models(base_url: str) -> list[str]:
    try:
        response = requests.get(
            f"{normalize_base_url(base_url)}/api/tags",
            timeout=5,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        raise OllamaConnectionError(
            "Ollama is not reachable. Start Ollama and try again."
        ) from error

    models = response.json().get("models", [])
    return [model.get("name", "") for model in models if model.get("name")]


def generate_text(
    base_url: str,
    model: str,
    prompt: str,
    system: str = "",
    temperature: float = 0.2,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> str:
    if not model.strip():
        raise ValueError("Ollama model is required.")
    if not prompt.strip():
        raise ValueError("Prompt is required.")

    payload = {
        "model": model.strip(),
        "prompt": prompt.strip(),
        "stream": False,
        "options": {
            "temperature": temperature,
        },
    }

    if system.strip():
        payload["system"] = system.strip()

    try:
        response = requests.post(
            f"{normalize_base_url(base_url)}/api/generate",
            json=payload,
            timeout=timeout_seconds,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        raise OllamaConnectionError(
            "Ollama generation failed. Confirm Ollama is running and the model is installed."
        ) from error

    generated_text = response.json().get("response", "").strip()
    if not generated_text:
        raise OllamaConnectionError("Ollama returned an empty response.")

    return generated_text
