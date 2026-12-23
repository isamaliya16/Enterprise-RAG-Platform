from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
import requests

from app.agents import corrective_rag_graph as corrective
from app.services import embedding, llm, rag, vector_store
from app.services.dependency_errors import DependencyUnavailable


def test_embedding_failure(monkeypatch):
    model = Mock()
    model.encode.side_effect = RuntimeError("simulated")
    monkeypatch.setattr(embedding, "load_embedding_model", lambda: model)
    with pytest.raises(DependencyUnavailable) as error:
        embedding.generate_embeddings([{"text": "policy"}])
    assert error.value.stage == "embedding"


def test_embedding_import_failure(monkeypatch):
    monkeypatch.setattr(
        embedding, "load_embedding_model",
        Mock(side_effect=ModuleNotFoundError("optional dependency failed")),
    )
    with pytest.raises(DependencyUnavailable) as error:
        embedding.generate_embeddings([{"text": "policy"}])
    assert error.value.stage == "embedding"


def test_retrieval_failure_closes_client(monkeypatch):
    client = Mock()
    client.query_points.side_effect = OSError("simulated")
    model = Mock()
    model.encode.return_value = np.array([1.0] + [0.0] * 383)
    monkeypatch.setattr(vector_store, "load_embedding_model", lambda: model)
    monkeypatch.setattr(vector_store, "get_qdrant_client", lambda: client)
    with pytest.raises(DependencyUnavailable) as error:
        vector_store.search_hybrid_chunks("policy", department_id=None, is_admin=True)
    assert error.value.stage == "retrieval"
    client.close.assert_called_once()


def test_generation_timeout(monkeypatch):
    monkeypatch.setattr(llm.requests, "post", Mock(side_effect=requests.exceptions.Timeout()))
    with pytest.raises(DependencyUnavailable) as error:
        llm.generate_response("policy")
    assert error.value.stage == "generation"


@pytest.mark.parametrize("stage", ["embedding", "retrieval", "generation"])
def test_both_rag_paths_report_dependency_failure(monkeypatch, stage):
    failure = DependencyUnavailable(stage)
    monkeypatch.setattr(rag, "rewrite_query", lambda question: question)
    monkeypatch.setattr(rag, "search_hybrid_chunks", Mock(side_effect=failure))
    monkeypatch.setattr(corrective, "corrective_rag_graph", SimpleNamespace(invoke=Mock(side_effect=failure)))
    responses = [
        rag.answer_question("policy", department_id=None, is_admin=True),
        corrective.run_corrective_rag("policy", department_id=None, is_admin=True),
    ]
    for response in responses:
        assert response["success"] is False
        assert response["status"] == "service_unavailable"
        assert response["failure_stage"] == stage
        assert response["sources"] == []


def test_empty_search_remains_distinct(monkeypatch):
    monkeypatch.setattr(rag, "rewrite_query", lambda question: question)
    monkeypatch.setattr(rag, "search_hybrid_chunks", lambda **kwargs: [])
    result = rag.answer_question("policy", department_id=None, is_admin=True)
    assert result["success"] is True
    assert result["sources"] == []


def test_programming_errors_are_not_suppressed(monkeypatch):
    monkeypatch.setattr(rag, "rewrite_query", lambda question: question)
    monkeypatch.setattr(rag, "search_hybrid_chunks", Mock(side_effect=KeyError("bug")))
    with pytest.raises(KeyError):
        rag.answer_question("policy", department_id=None, is_admin=True)
