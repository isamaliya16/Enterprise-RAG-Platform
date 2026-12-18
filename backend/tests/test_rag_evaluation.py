import pytest

from app.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


def test_precision_at_k():
    retrieved = ["doc1", "doc2", "doc3", "doc4"]
    relevant = {"doc1", "doc3"}

    assert precision_at_k(retrieved, relevant, k=4) == 0.5


def test_recall_at_k():
    retrieved = ["doc1", "doc2", "doc3"]
    relevant = {"doc1", "doc3", "doc5"}

    assert recall_at_k(retrieved, relevant, k=3) == pytest.approx(2 / 3)


def test_reciprocal_rank_first_result():
    retrieved = ["doc1", "doc2", "doc3"]
    relevant = {"doc1", "doc3"}

    assert reciprocal_rank(retrieved, relevant) == 1.0


def test_reciprocal_rank_second_result():
    retrieved = ["doc1", "doc2", "doc3"]
    relevant = {"doc2", "doc3"}

    assert reciprocal_rank(retrieved, relevant) == 0.5


def test_no_relevant_documents_retrieved():
    retrieved = ["doc1", "doc2"]
    relevant = {"doc3"}

    assert precision_at_k(retrieved, relevant, k=2) == 0.0
    assert recall_at_k(retrieved, relevant, k=2) == 0.0
    assert reciprocal_rank(retrieved, relevant) == 0.0


def test_invalid_k():
    with pytest.raises(ValueError):
        precision_at_k(["doc1"], {"doc1"}, k=0)

    with pytest.raises(ValueError):
        recall_at_k(["doc1"], {"doc1"}, k=0)
