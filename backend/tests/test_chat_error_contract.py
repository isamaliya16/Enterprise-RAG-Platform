from types import SimpleNamespace

import pytest

from app.api import chat


@pytest.mark.parametrize("stage", ["embedding", "retrieval", "generation"])
def test_chat_returns_unavailable_status_for_dependency_failure(monkeypatch, stage):
    monkeypatch.setattr(chat, "run_routing_graph", lambda **kwargs: {
        "rag_result": {"status": "service_unavailable", "failure_stage": stage},
    })
    response = chat.ask_question(
        chat.ChatRequest(question="Annual leave?"),
        current_user=SimpleNamespace(id=1, department_id=None, role=None),
    )
    assert response.status_code == 503


def test_chat_preserves_empty_search_response(monkeypatch):
    result = {"rag_result": {"status": "no_relevant_documents", "sources": []}}
    monkeypatch.setattr(chat, "run_routing_graph", lambda **kwargs: result)
    assert chat.ask_question(
        chat.ChatRequest(question="Annual leave?"),
        current_user=SimpleNamespace(id=1, department_id=None, role=None),
    ) == result
