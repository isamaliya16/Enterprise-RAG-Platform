
import os

import requests
from openai import OpenAI, OpenAIError

from app.services.dependency_errors import DependencyUnavailable


OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:4b-32k")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")


def generate_response(prompt: str) -> str:
    """
    Generate a response using the configured provider.
    """

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    if LLM_PROVIDER == "openai":
        try:
            response = OpenAI().responses.create(model=OPENAI_MODEL, input=prompt)
            answer = (response.output_text or "").strip()
            if not answer:
                raise DependencyUnavailable("generation")
            return answer
        except OpenAIError as exc:
            raise DependencyUnavailable("generation") from exc

    if LLM_PROVIDER != "ollama":
        raise ValueError("Unsupported LLM provider.")

    url = f"{OLLAMA_BASE_URL}/api/generate"

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 256,
        },
    }

    try:
        response = requests.post(
            url,
            json=payload,
            timeout=180,
        )

        response.raise_for_status()

        result = response.json()

        answer = result.get("response", "").strip()

        if not answer:
            raise DependencyUnavailable("generation")

        return answer

    except requests.exceptions.RequestException as exc:
        raise DependencyUnavailable("generation") from exc
