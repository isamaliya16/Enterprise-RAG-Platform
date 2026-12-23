
import os
import re
from uuid import uuid5, NAMESPACE_URL

from rank_bm25 import BM25Okapi
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from app.services.embedding import load_embedding_model
from app.services.dependency_errors import DependencyUnavailable

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    FilterSelector,
)

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY") or None

COLLECTION_NAME = "enterprise_documents"

VECTOR_SIZE = 384


def encode_query(query: str):
    try:
        model = load_embedding_model()
        return model.encode(query, normalize_embeddings=True).tolist()
    except (RuntimeError, OSError) as exc:
        raise DependencyUnavailable("embedding") from exc


def build_department_filter(
    department_id: int | None,
    is_admin: bool,
) -> Filter | None:
    """
    Admin can access all documents.
    Employees can access:
    1. Company-wide documents.
    2. Documents belonging to their department.
    """

    if not isinstance(is_admin, bool):
        raise ValueError("Admin status must be explicitly provided.")

    if is_admin:
        return None

    conditions = [
        FieldCondition(
            key="access_scope",
            match=MatchValue(value="company"),
        )
    ]

    if department_id is not None:
        if (
            not isinstance(department_id, int)
            or isinstance(department_id, bool)
            or department_id <= 0
        ):
            raise ValueError("Invalid department ID.")

        conditions.append(
            FieldCondition(
                key="department_id",
                match=MatchValue(value=department_id),
            )
        )

    return Filter(should=conditions)


def get_qdrant_client() -> QdrantClient:
    return QdrantClient(
        url=QDRANT_URL,
        api_key=QDRANT_API_KEY,
    )


def create_collection() -> dict:
    client = get_qdrant_client()

    try:
        existing = [
            item.name
            for item in client.get_collections().collections
        ]

        if COLLECTION_NAME in existing:
            return {
                "success": True,
                "message": "Collection already exists.",
                "collection_name": COLLECTION_NAME,
            }

        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE,
            ),
        )

        return {
            "success": True,
            "message": "Collection created successfully.",
            "collection_name": COLLECTION_NAME,
        }

    finally:
        client.close()


def get_collection_info() -> dict:
    client = get_qdrant_client()

    try:
        info = client.get_collection(COLLECTION_NAME)

        return {
            "collection_name": COLLECTION_NAME,
            "points_count": info.points_count,
            "indexed_vectors_count": info.indexed_vectors_count,
            "status": str(info.status),
        }

    finally:
        client.close()


def store_embeddings(embedded_chunks: list[dict]) -> dict:
    """
    Store document chunks and their embeddings in Qdrant.

    Department information is stored as top-level payload fields
    so Qdrant can filter documents securely.
    """

    if not embedded_chunks:
        raise ValueError("No embedded chunks provided.")

    points = []

    for chunk in embedded_chunks:

        vector = chunk["embedding"]

        if len(vector) != VECTOR_SIZE:
            raise ValueError(
                f"Expected {VECTOR_SIZE} dimensions, got {len(vector)}."
            )

        metadata = chunk["metadata"]

        document_id = metadata["document_id"]
        chunk_id = chunk["chunk_id"]

        # Generate a stable UUID for each chunk.
        point_id = str(
            uuid5(
                NAMESPACE_URL,
                chunk_id,
            )
        )

        payload = {
            "chunk_id": chunk_id,
            "document_id": document_id,
            "text": chunk["text"],
            "metadata": metadata,

            # Department-level security fields.
            "department_id": metadata.get("department_id"),
            "department_name": metadata.get("department_name"),
            "uploaded_by": metadata.get("uploaded_by"),
        
            "access_scope": metadata.get("access_scope", "department"),
        }

        points.append(
            PointStruct(
                id=point_id,
                vector=vector,
                payload=payload,
            )
        )

    client = get_qdrant_client()

    try:
        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True,
        )

        return {
            "success": True,
            "message": "Embeddings stored successfully.",
            "collection_name": COLLECTION_NAME,
            "stored_points": len(points),
        }

    finally:
        client.close()


def search_similar_chunks(
    query: str,
    limit: int = 5,
    score_threshold: float = 0.60,
    *,
    department_id: int | None,
    is_admin: bool,
) -> list[dict]:
    """
    Search for relevant document chunks using vector similarity.

    Non-admin users are restricted to their own department.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if limit <= 0:
        raise ValueError("Search limit must be greater than zero.")

    if not 0 <= score_threshold <= 1:
        raise ValueError("Score threshold must be between 0 and 1.")

    department_filter = build_department_filter(
        department_id=department_id,
        is_admin=is_admin,
    )

    query_vector = encode_query(query)

    client = get_qdrant_client()

    try:
        results = client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            query_filter=department_filter,
            limit=limit,
            score_threshold=score_threshold,
            with_payload=True,
        ).points

        return [
            {
                "score": result.score,
                "text": result.payload.get("text"),
                "chunk_id": result.payload.get("chunk_id"),
                "document_id": result.payload.get("document_id"),
                "metadata": result.payload.get("metadata"),
            }
            for result in results
        ]

    except (ResponseHandlingException, UnexpectedResponse, OSError) as exc:
        raise DependencyUnavailable("retrieval") from exc
    finally:
        client.close()


def search_hybrid_chunks(
    query: str,
    limit: int = 5,
    rrf_k: int = 60,
    vector_score_threshold: float = 0.65,
    *,
    department_id: int | None,
    is_admin: bool,
) -> list[dict]:
    """
    Combine vector search and BM25 keyword search using RRF.

    Both retrieval methods apply the same department filter.
    Admin can search globally.
    Other users can search only their assigned department.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if limit <= 0:
        raise ValueError("Search limit must be greater than zero.")

    if rrf_k <= 0:
        raise ValueError("RRF constant must be greater than zero.")

    if not 0 <= vector_score_threshold <= 1:
        raise ValueError("Vector score threshold must be between 0 and 1.")

    department_filter = build_department_filter(
        department_id=department_id,
        is_admin=is_admin,
    )

    stop_words = {
        "a", "an", "the", "is", "are", "was", "were",
        "what", "who", "when", "where", "why", "how",
        "many", "much", "do", "does", "did",
        "can", "could", "would", "should",
        "i", "we", "they", "you", "he", "she",
        "and", "or", "to", "of", "in", "on", "for",
        "from", "with", "by", "per", "their", "this",
        "that", "it", "be", "have", "has",
        "company", "s",
    }

    def tokenize(text: str) -> list[str]:
        return [
            word
            for word in re.findall(r"\b\w+\b", text.lower())
            if word not in stop_words
        ]

    candidate_limit = max(limit * 3, 10)

    query_vector = encode_query(query)

    client = get_qdrant_client()

    try:
        # 1. Department-filtered vector search.
        vector_points = client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            query_filter=department_filter,
            limit=candidate_limit,
            score_threshold=vector_score_threshold,
            with_payload=True,
        ).points

        # 2. Department-filtered document retrieval for BM25.
        all_points = []
        offset = None

        while True:
            points, next_offset = client.scroll(
                collection_name=COLLECTION_NAME,
                scroll_filter=department_filter,
                limit=1000,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )

            all_points.extend(points)

            if next_offset is None:
                break

            offset = next_offset

        documents = [
            point
            for point in all_points
            if point.payload
            and point.payload.get("text")
            and point.payload.get("chunk_id")
        ]

        if not documents:
            return []

        # 3. BM25 keyword search.
        tokenized_documents = [
            tokenize(point.payload["text"])
            for point in documents
        ]

        query_tokens = tokenize(query)

        if query_tokens and any(tokenized_documents):
            bm25 = BM25Okapi(tokenized_documents)
            bm25_scores = bm25.get_scores(query_tokens)
        else:
            bm25_scores = [0.0] * len(documents)

        bm25_ranked_indices = sorted(
            range(len(bm25_scores)),
            key=lambda index: bm25_scores[index],
            reverse=True,
        )

        bm25_indices = [
            index
            for index in bm25_ranked_indices
            if bm25_scores[index] > 0
        ][:candidate_limit]

        # Map chunk IDs to their BM25 scores.
        bm25_score_by_chunk = {
            document.payload["chunk_id"]: float(bm25_scores[index])
            for index, document in enumerate(documents)
        }

        # 4. Create RRF rankings.
        fused_results = {}

        def add_result(point, rank: int, search_type: str):
            payload = point.payload
            chunk_id = payload.get("chunk_id")

            if not chunk_id:
                return

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    "text": payload.get("text"),
                    "chunk_id": chunk_id,
                    "document_id": payload.get("document_id"),
                    "metadata": payload.get("metadata"),
                    "department_id": payload.get("department_id"),
                    "department_name": payload.get("department_name"),
                    "vector_score": None,
                    "bm25_score": None,
                    "rrf_score": 0.0,
                }

            result = fused_results[chunk_id]
            result["rrf_score"] += 1 / (rrf_k + rank)

            if search_type == "vector":
                result["vector_score"] = float(point.score)

            elif search_type == "bm25":
                result["bm25_score"] = bm25_score_by_chunk.get(chunk_id)

        for rank, point in enumerate(vector_points, start=1):
            add_result(point, rank, "vector")

        for rank, index in enumerate(bm25_indices, start=1):
            add_result(documents[index], rank, "bm25")

        # 5. Keep results supported by vector relevance.
        relevant_results = [
            result
            for result in fused_results.values()
            if result["vector_score"] is not None
            and result["vector_score"] >= vector_score_threshold
        ]

        # 6. Sort by RRF score.
        results = sorted(
            relevant_results,
            key=lambda item: item["rrf_score"],
            reverse=True,
        )

        for result in results:
            result["score"] = result["rrf_score"]

        return results[:limit]

    except (ResponseHandlingException, UnexpectedResponse, OSError) as exc:
        raise DependencyUnavailable("retrieval") from exc
    finally:
        client.close()



def delete_document_embeddings(
    document_id: str,
    *,
    department_id: int | None,
    is_admin: bool,
) -> dict:
    """Delete only the authorized document's Qdrant points."""

    if not isinstance(document_id, str) or not document_id.strip():
        raise ValueError("A valid document ID is required.")

    if not isinstance(is_admin, bool):
        raise ValueError("Admin status must be explicitly provided.")

    conditions = [
        FieldCondition(
            key="document_id",
            match=MatchValue(value=document_id),
        )
    ]

    if not is_admin:
        if (
            not isinstance(department_id, int)
            or isinstance(department_id, bool)
            or department_id <= 0
        ):
            raise ValueError("A valid department ID is required.")

        conditions.append(
            FieldCondition(
                key="department_id",
                match=MatchValue(value=department_id),
            )
        )

    delete_filter = Filter(must=conditions)

    client = get_qdrant_client()

    try:
        result = client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=FilterSelector(
                filter=delete_filter
            ),
            wait=True,
        )

        return {
            "success": True,
            "document_id": document_id,
            "status": str(result.status),
        }

    finally:
        client.close()
