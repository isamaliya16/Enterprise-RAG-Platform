
from functools import lru_cache

from app.services.dependency_errors import DependencyUnavailable

MODEL_NAME = "BAAI/bge-small-en-v1.5"


@lru_cache(maxsize=1)
def load_embedding_model():
    """
    Load the embedding model once and reuse it.
    """
    from sentence_transformers import SentenceTransformer

    print(f"Loading embedding model: {MODEL_NAME}")

    model = SentenceTransformer(MODEL_NAME)

    print(f"Embedding model loaded on: {model.device}")

    return model


def generate_embeddings(chunks: list[dict]) -> list[dict]:
    """
    Generate one normalized embedding vector per chunk.
    Preserve the original chunk information and metadata.
    """

    if not chunks:
        raise ValueError("No chunks provided for embedding.")

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    if any(not text.strip() for text in texts):
        raise ValueError("Chunk text cannot be empty.")

    try:
        model = load_embedding_model()
        vectors = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=True,
            convert_to_numpy=True,
        )
    except (ImportError, RuntimeError, OSError) as exc:
        raise DependencyUnavailable("embedding") from exc

    results = []

    for chunk, vector in zip(chunks, vectors):
        results.append({
            **chunk,
            "embedding": vector.tolist(),
            "embedding_dimensions": len(vector),
        })

    return results
