from app.services.vector_store import search_hybrid_chunks
from app.services.prompt_builder import build_rag_prompt
from app.services.llm import generate_response
from app.services.query_rewriter import rewrite_query
from app.services.context_compressor import compress_retrieved_chunks


def answer_question(
    question: str,
    limit: int = 5,
    *,
    department_id: int | None,
    is_admin: bool,
) -> dict:
    """
    Secure RAG pipeline:
    1. Rewrite query
    2. Retrieve department-authorized chunks
    3. Compress context
    4. Generate grounded answer
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if limit <= 0:
        raise ValueError("Limit must be greater than zero.")

    if not is_admin and (
        department_id is None or department_id <= 0
    ):
        raise ValueError(
            "A valid department ID is required for document retrieval."
        )

    # 1. Rewrite question.
    rewritten_query = rewrite_query(question)

    # 2. Department-filtered hybrid retrieval.
    retrieved_chunks = search_hybrid_chunks(
        query=rewritten_query,
        limit=limit,
        department_id=department_id,
        is_admin=is_admin,
    )

    fallback_answer = (
        "I could not find this information "
        "in the available documents."
    )

    if not retrieved_chunks:
        return {
            "success": True,
            "question": question,
            "rewritten_query": rewritten_query,
            "answer": fallback_answer,
            "retrieval_method": "hybrid_search",
            "compression_applied": False,
            "sources": [],
        }

    # 3. Compress retrieved context.
    compressed_chunks = compress_retrieved_chunks(
        question=question,
        retrieved_chunks=retrieved_chunks,
    )

    if not compressed_chunks:
        return {
            "success": True,
            "question": question,
            "rewritten_query": rewritten_query,
            "answer": fallback_answer,
            "retrieval_method": "hybrid_search",
            "compression_applied": False,
            "sources": [],
        }

    # 4. Build grounded prompt.
    prompt = build_rag_prompt(
        question=question,
        retrieved_chunks=compressed_chunks,
    )

    # 5. Generate answer.
    answer = generate_response(prompt)

    # 6. Prepare source information.
    sources = [
        {
            "document_id": chunk["document_id"],
            "chunk_id": chunk["chunk_id"],
            "score": round(chunk["rrf_score"], 4),
            "vector_score": (
                round(chunk["vector_score"], 4)
                if chunk["vector_score"] is not None
                else None
            ),
            "bm25_score": (
                round(chunk["bm25_score"], 4)
                if chunk["bm25_score"] is not None
                else None
            ),
        }
        for chunk in compressed_chunks
    ]

    # 7. Compression statistics.
    original_characters = sum(
        len(chunk.get("original_text", ""))
        for chunk in compressed_chunks
    )

    compressed_characters = sum(
        len(chunk["text"])
        for chunk in compressed_chunks
    )

    compression_ratio = (
        round(
            (1 - compressed_characters / original_characters) * 100,
            2,
        )
        if original_characters > 0
        else 0
    )

    return {
        "success": True,
        "question": question,
        "rewritten_query": rewritten_query,
        "answer": answer,
        "retrieval_method": "hybrid_search",
        "compression_applied": True,
        "compression_stats": {
            "original_characters": original_characters,
            "compressed_characters": compressed_characters,
            "reduction_percentage": compression_ratio,
        },
        "sources": sources,
    }