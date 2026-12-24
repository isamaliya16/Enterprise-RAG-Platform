from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from openai import APIConnectionError

from app.services import llm
from app.services.dependency_errors import DependencyUnavailable


def test_openai_generation(monkeypatch):
    client = Mock()
    client.responses.create.return_value = SimpleNamespace(output_text=" Answer ")
    monkeypatch.setattr(llm, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(llm, "OPENAI_MODEL", "gpt-6-luna")
    monkeypatch.setattr(llm, "OpenAI", Mock(return_value=client))
    assert llm.generate_response("Question") == "Answer"
    client.responses.create.assert_called_once_with(model="gpt-6-luna", input="Question")


def test_openai_api_failure(monkeypatch):
    client = Mock()
    client.responses.create.side_effect = APIConnectionError(
        request=httpx.Request("POST", "https://example.invalid")
    )
    monkeypatch.setattr(llm, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(llm, "OpenAI", Mock(return_value=client))
    with pytest.raises(DependencyUnavailable) as error:
        llm.generate_response("Question")
    assert error.value.stage == "generation"


@pytest.mark.parametrize("output", ["", "   ", None])
def test_openai_empty_response(monkeypatch, output):
    client = Mock()
    client.responses.create.return_value = SimpleNamespace(output_text=output)
    monkeypatch.setattr(llm, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(llm, "OpenAI", Mock(return_value=client))
    with pytest.raises(DependencyUnavailable) as error:
        llm.generate_response("Question")
    assert error.value.stage == "generation"


def test_ollama_request_unchanged(monkeypatch):
    response = Mock()
    response.json.return_value = {"response": " Answer "}
    post = Mock(return_value=response)
    monkeypatch.setattr(llm, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(llm.requests, "post", post)
    assert llm.generate_response("Question") == "Answer"
    post.assert_called_once_with(
        f"{llm.OLLAMA_BASE_URL}/api/generate",
        json={
            "model": llm.OLLAMA_MODEL,
            "prompt": "Question",
            "stream": False,
            "think": False,
            "options": {"temperature": 0.2, "num_predict": 256},
        },
        timeout=180,
    )
    response.raise_for_status.assert_called_once()
