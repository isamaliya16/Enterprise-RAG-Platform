import numpy as np
import pytest
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from app.services import vector_store


@pytest.fixture
def memory_store(monkeypatch):
    client = QdrantClient(":memory:")
    client.create_collection(
        collection_name=vector_store.COLLECTION_NAME,
        vectors_config=VectorParams(size=vector_store.VECTOR_SIZE, distance=Distance.COSINE),
    )

    class ClientProxy:
        def __getattr__(self, name):
            return getattr(client, name)

        def close(self):
            pass

    class FakeModel:
        def encode(self, text, **kwargs):
            vector = np.zeros(vector_store.VECTOR_SIZE, dtype=np.float32)
            vector[0] = 1
            return vector

    monkeypatch.setattr(vector_store, "get_qdrant_client", lambda: ClientProxy())
    monkeypatch.setattr(vector_store, "load_embedding_model", lambda: FakeModel())
    try:
        yield
    finally:
        client.close()


def store_texts(texts):
    vector = [1.0] + [0.0] * (vector_store.VECTOR_SIZE - 1)
    vector_store.store_embeddings([
        {
            "chunk_id": f"doc-{index}_0",
            "text": text,
            "metadata": {"document_id": f"doc-{index}", "access_scope": "company"},
            "embedding": vector,
        }
        for index, text in enumerate(texts)
    ])


def test_hybrid_search_falls_back_to_vectors_for_stopwords(memory_store):
    store_texts(["the and"])

    results = vector_store.search_hybrid_chunks("leave policy", department_id=None, is_admin=True)

    assert len(results) == 1
    assert results[0]["text"] == "the and"
    assert results[0]["vector_score"] == pytest.approx(1.0)
    assert results[0]["bm25_score"] is None


def test_hybrid_search_ranks_keyword_match(memory_store):
    store_texts(["annual leave policy", "travel expense rules", "parking permit rules"])

    results = vector_store.search_hybrid_chunks("annual leave", department_id=None, is_admin=True)

    assert results[0]["text"] == "annual leave policy"
    assert results[0]["bm25_score"] > 0


def test_hybrid_search_returns_vectors_for_stopword_query(memory_store):
    store_texts(["annual leave policy"])

    results = vector_store.search_hybrid_chunks("what is it", department_id=None, is_admin=True)

    assert len(results) == 1
    assert results[0]["text"] == "annual leave policy"
    assert results[0]["vector_score"] == pytest.approx(1.0)
    assert results[0]["bm25_score"] is None
