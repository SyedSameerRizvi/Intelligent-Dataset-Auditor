import json
import logging
from typing import Any

import httpx

from app.core.config import settings

log = logging.getLogger(__name__)


class GroqLLMClient:
    """
    Groq provides an OpenAI-compatible Chat Completions API.
    We keep this client minimal, explicit, and robust.
    """

    def __init__(self) -> None:
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY is empty")
        self.base_url = "https://api.groq.com/openai/v1"
        self.model = settings.llm_model or "llama-3.1-70b-versatile"

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        payload = {
        "model": self.model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 900,
            "response_format": {"type": "json_object"},
        }


        headers = {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        }

        with httpx.Client(timeout=30.0) as client:
            r = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()

        content = data["choices"][0]["message"]["content"]
        return _strict_json_parse(content)


def _strict_json_parse(text: str) -> dict[str, Any]:
    """
    Attempts to parse strict JSON.
    If the model wraps JSON in text, we try to extract the first JSON object.
    """
    text = text.strip()

    # Fast path: pure JSON
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass

    # Extraction path: find first {...}
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        obj = json.loads(candidate)
        if isinstance(obj, dict):
            return obj

    raise ValueError("LLM did not return valid JSON object")
