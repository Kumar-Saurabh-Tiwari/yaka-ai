from pathlib import Path

import httpx

from app.core.config import get_settings


def ollama_base_url(configured_url: str | None = None) -> str:
    url = (configured_url or get_settings().ollama_url).rstrip("/")
    if Path("/.dockerenv").exists() and url.startswith(("http://localhost", "http://127.0.0.1")):
        url = url.replace("http://localhost", "http://host.docker.internal", 1)
        url = url.replace("http://127.0.0.1", "http://host.docker.internal", 1)
    return url


async def list_ollama_models(base_url: str | None = None) -> list[dict]:
    url = ollama_base_url(base_url)
    timeout = get_settings().ollama_timeout_seconds
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.get(f"{url}/api/tags")
        response.raise_for_status()
        return response.json().get("models", [])


async def test_ollama(base_url: str | None = None, model: str | None = None) -> dict:
    url = ollama_base_url(base_url)
    selected_model = model or get_settings().ollama_default_model
    timeout = get_settings().ollama_timeout_seconds
    async with httpx.AsyncClient(timeout=timeout) as client:
        tags = await client.get(f"{url}/api/tags")
        tags.raise_for_status()
        available = {item["name"] for item in tags.json().get("models", [])}
        if selected_model not in available:
            raise ValueError(
                f"Model '{selected_model}' is not installed. Available: {', '.join(sorted(available))}"
            )
        response = await client.post(
            f"{url}/api/generate",
            json={"model": selected_model, "prompt": "Reply with exactly: YAKA Ollama OK", "stream": False},
        )
        response.raise_for_status()
        body = response.json()
    return {
        "provider": "ollama",
        "status": "connected",
        "base_url": url,
        "model": selected_model,
        "response": (body.get("response") or "").strip(),
    }


async def generate_ollama(prompt: str, base_url: str | None = None, model: str | None = None) -> dict:
    url = ollama_base_url(base_url)
    selected_model = model or get_settings().ollama_default_model
    timeout = get_settings().ollama_timeout_seconds
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{url}/api/generate",
            json={
                "model": selected_model,
                "prompt": prompt,
                "stream": False,
                "think": False,
                "options": {
                    "temperature": 0.2,
                    "top_p": 0.9,
                    "num_predict": 700,
                    "num_ctx": 4096,
                },
            },
        )
        response.raise_for_status()
        body = response.json()
    return {
        "provider": "ollama",
        "model": selected_model,
        "response": body.get("response") or "",
        "prompt_tokens": body.get("prompt_eval_count"),
        "completion_tokens": body.get("eval_count"),
    }
