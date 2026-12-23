import pytest

from app.agents import corrective_rag_graph
from app.services import rag
from app.services.prompt_builder import validate_source_references


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("Policy [Source 99].", "Policy ."),
        ("Policy [Source 1].", "Policy [Source 1]."),
        ("[Source 1] Policy [Source 99] and [Source 2].", "[Source 1] Policy  and ."),
        ("No citations here.", "No citations here."),
    ],
)
def test_source_reference_validation(answer, expected):
    assert validate_source_references(answer, [{"text": "Policy"}]) == expected


def test_only_chunks_in_prompt_are_valid_sources():
    chunks = [{"text": " "}, {"text": "Policy"}]
    assert validate_source_references("[Source 1] [Source 2]", chunks) == " [Source 2]"


def test_both_rag_paths_validate_generated_citations(monkeypatch):
    chunk = {
        "text": "Annual leave is 20 days.",
        "document_id": "doc-1",
        "chunk_id": "doc-1_0",
        "rrf_score": 0.03,
        "vector_score": 0.9,
        "bm25_score": None,
    }
    answer = "Annual leave [Source 1] [Source 99]."
    monkeypatch.setattr(rag, "rewrite_query", lambda question: question)
    monkeypatch.setattr(rag, "search_hybrid_chunks", lambda **kwargs: [chunk])
    monkeypatch.setattr(rag, "generate_response", lambda prompt: answer)
    monkeypatch.setattr(corrective_rag_graph, "generate_response", lambda prompt: answer)

    basic = rag.answer_question("Annual leave?", department_id=None, is_admin=True)
    corrective = corrective_rag_graph.generate_answer_node({
        "question": "Annual leave?", "relevant_chunks": [chunk],
    })
    assert basic["answer"] == corrective["answer"] == "Annual leave [Source 1] ."
