from types import SimpleNamespace

import pytest

from app.agents import corrective_rag_graph as corrective
from app.services import rag


@pytest.mark.parametrize(
    ("metadata", "expected"),
    [
        ({"filename": "leave.pdf", "total_pages": 3, "chunk_index": 0},
         {"filename": "leave.pdf", "total_pages": 3, "chunk_index": 0}),
        ({"filename": "policy.pdf", "access_scope": "department", "department_name": "Finance"},
         {"filename": "policy.pdf", "access_scope": "department", "department_name": "Finance"}),
        ({"filename": "company.txt", "access_scope": "company", "department_name": None},
         {"filename": "company.txt", "access_scope": "company"}),
        ({"access_scope": "company"}, {"access_scope": "company"}),
        ({"access_scope": "invalid", "department_name": []}, {}),
        (None, {}),
        ("invalid", {}),
        ({"filename": [], "total_pages": "3", "chunk_index": False}, {}),
    ],
)
def test_source_metadata_in_both_rag_responses(monkeypatch, metadata, expected):
    chunk = {
        "text": "Annual leave is 20 days.", "document_id": "doc-1",
        "chunk_id": "doc-1_0", "rrf_score": 0.03, "vector_score": 0.9,
        "bm25_score": None, "metadata": metadata,
    }
    monkeypatch.setattr(rag, "rewrite_query", lambda question: question)
    monkeypatch.setattr(rag, "search_hybrid_chunks", lambda **kwargs: [chunk])
    monkeypatch.setattr(rag, "generate_response", lambda prompt: "Annual leave.")
    monkeypatch.setattr(corrective, "corrective_rag_graph", SimpleNamespace(
        invoke=lambda state: {
            "question": state["question"], "rewritten_query": state["question"],
            "answer": "Annual leave.", "status": "success", "retrieval_attempts": 1,
            "retrieved_chunks": [chunk], "relevant_chunks": [chunk],
        }
    ))
    responses = [
        rag.answer_question("Annual leave?", department_id=None, is_admin=True),
        corrective.run_corrective_rag("Annual leave?", department_id=None, is_admin=True),
    ]
    for response in responses:
        source = response["sources"][0]
        assert source["document_id"] == "doc-1"
        assert source["chunk_id"] == "doc-1_0"
        assert {key: source[key] for key in ("filename", "total_pages", "chunk_index", "access_scope", "department_name")
                if key in source} == expected
