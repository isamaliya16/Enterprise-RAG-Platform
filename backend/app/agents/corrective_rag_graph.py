
import re
from typing import TypedDict, Literal

from langgraph.graph import StateGraph, START, END

from app.services.query_rewriter import rewrite_query
from app.services.vector_store import search_hybrid_chunks
from app.services.relevance_evaluator import evaluate_chunk_relevance
from app.services.prompt_builder import build_rag_prompt, validate_source_references
from app.services.llm import generate_response
from app.services.source_metadata import source_metadata
from app.services.dependency_errors import DependencyUnavailable


MAX_RETRIEVAL_ATTEMPTS = 2


def validate_corrected_query(
    corrected_query: str,
    previous_query: str,
    original_question: str,
) -> str:
    candidate = corrected_query.strip().strip("\"'").strip()
    candidate = " ".join(candidate.split())

    if not candidate or len(candidate) > 200:
        return original_question

    if re.search(r"\[[^\]]*\]", candidate):
        return original_question

    placeholder_terms = [
        "company name",
        "your company",
        "insert company",
        "placeholder",
        "unknown company",
    ]

    candidate_lower = candidate.lower()

    if any(term in candidate_lower for term in placeholder_terms):
        return original_question

    normalize = lambda value: re.sub(
        r"\W+", " ", value.lower()
    ).strip()

    if normalize(candidate) == normalize(previous_query):
        return original_question

    return candidate


class CorrectiveRAGState(TypedDict):
    question: str
    rewritten_query: str
    retrieved_chunks: list[dict]
    relevant_chunks: list[dict]
    retrieval_attempts: int
    answer: str
    status: str
    department_id: int | None
    is_admin: bool
    retrieval_limit: int


# Node 1: Department-scoped document retrieval
def retrieve_documents_node(state: CorrectiveRAGState) -> dict:
    attempt = state["retrieval_attempts"] + 1
    query = state["rewritten_query"]

    if not query:
        query = rewrite_query(state["question"])

    print(f"\nRetrieval Agent: Attempt {attempt}")
    print("Search query:", query)

    chunks = search_hybrid_chunks(
        query=query,
        limit=state["retrieval_limit"],
        vector_score_threshold=0.65,
        department_id=state["department_id"],
        is_admin=state["is_admin"],
    )

    print("Retrieved chunks:", len(chunks))

    return {
        "rewritten_query": query,
        "retrieved_chunks": chunks,
        "retrieval_attempts": attempt,
        "relevant_chunks": [],
    }


# Node 2: Evaluate document relevance
def grade_documents_node(state: CorrectiveRAGState) -> dict:
    print("Relevance Evaluator: Checking documents.")

    relevant_chunks = []

    for index, chunk in enumerate(
        state["retrieved_chunks"], start=1
    ):
        evaluation = evaluate_chunk_relevance(
            question=state["question"],
            chunk_text=chunk["text"],
        )

        print(
            f"Chunk {index}:",
            "RELEVANT" if evaluation["relevant"]
            else "IRRELEVANT",
        )

        if evaluation["relevant"]:
            relevant_chunks.append(chunk)

    print("Relevant chunks:", len(relevant_chunks))

    return {"relevant_chunks": relevant_chunks}


# Node 3: Decide next step
def select_next_step(
    state: CorrectiveRAGState,
) -> Literal["generate_answer", "correct_query", "fallback"]:

    if state["relevant_chunks"]:
        return "generate_answer"

    if state["retrieval_attempts"] < MAX_RETRIEVAL_ATTEMPTS:
        return "correct_query"

    return "fallback"


# Node 4: Correct search query
def correct_query_node(state: CorrectiveRAGState) -> dict:
    print("Query Correction Agent: Improving search query.")

    prompt = f"""
You are a search query optimization assistant.

The previous search did not find relevant documents.

Original user question:
{state['question']}

Previous search query:
{state['rewritten_query']}

Create a different, specific search query.

Rules:
- Preserve the original question's meaning.
- Do not use placeholders.
- Do not invent company names or facts.
- Do not answer the question.
- Return only one concise search query.
"""

    llm_response = generate_response(prompt)

    corrected_query = validate_corrected_query(
        corrected_query=llm_response,
        previous_query=state["rewritten_query"],
        original_question=state["question"],
    )

    if corrected_query == state["question"]:
        print("Invalid correction. Using original question.")
    else:
        print("Validated corrected query:", corrected_query)

    return {"rewritten_query": corrected_query}


# Node 5: Generate grounded answer
def generate_answer_node(state: CorrectiveRAGState) -> dict:
    print("Answer Agent: Generating grounded answer.")

    prompt = build_rag_prompt(
        question=state["question"],
        retrieved_chunks=state["relevant_chunks"],
    )

    answer = validate_source_references(generate_response(prompt), state["relevant_chunks"])

    return {
        "answer": answer,
        "status": "success",
    }


# Node 6: Safe fallback
def fallback_node(state: CorrectiveRAGState) -> dict:
    print("Fallback Node: No relevant documents found.")

    return {
        "answer": (
            "I could not find this information "
            "in the available documents."
        ),
        "status": "no_relevant_documents",
    }


# Build graph
workflow = StateGraph(CorrectiveRAGState)

workflow.add_node("retrieve_documents", retrieve_documents_node)
workflow.add_node("grade_documents", grade_documents_node)
workflow.add_node("correct_query", correct_query_node)
workflow.add_node("generate_answer", generate_answer_node)
workflow.add_node("fallback", fallback_node)

workflow.add_edge(START, "retrieve_documents")
workflow.add_edge("retrieve_documents", "grade_documents")

workflow.add_conditional_edges(
    "grade_documents",
    select_next_step,
    {
        "generate_answer": "generate_answer",
        "correct_query": "correct_query",
        "fallback": "fallback",
    },
)

workflow.add_edge("correct_query", "retrieve_documents")
workflow.add_edge("generate_answer", END)
workflow.add_edge("fallback", END)

corrective_rag_graph = workflow.compile()


# Public function: security parameters are mandatory
def run_corrective_rag(
    question: str,
    *,
    department_id: int | None,
    is_admin: bool,
    limit: int = 5,
) -> dict:
    
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 10:
        raise ValueError("Retrieval limit must be between 1 and 10.")

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not is_admin and (
        department_id is None or department_id <= 0
    ):
        raise PermissionError(
            "A valid department is required for document retrieval."
        )

    initial_state: CorrectiveRAGState = {
        "question": question.strip(),
        "rewritten_query": "",
        "retrieved_chunks": [],
        "relevant_chunks": [],
        "retrieval_attempts": 0,
        "answer": "",
        "status": "",
        "department_id": department_id,
        "is_admin": is_admin,
        "retrieval_limit": limit,
    }

    try:
        result = corrective_rag_graph.invoke(initial_state)
    except DependencyUnavailable as exc:
        return {
            "success": False,
            "question": initial_state["question"],
            "rewritten_query": initial_state["question"],
            "answer": str(exc),
            "status": "service_unavailable",
            "failure_stage": exc.stage,
            "retrieval_attempts": 0,
            "retrieved_chunks": 0,
            "relevant_chunks": 0,
            "retrieval_method": "hybrid_search",
            "sources": [],
            "corrective_rag": True,
        }

    sources = [
        {
            **source_metadata(chunk),
            "document_id": chunk["document_id"],
            "chunk_id": chunk["chunk_id"],
            "vector_score": chunk["vector_score"],
            "bm25_score": chunk["bm25_score"],
            "rrf_score": chunk["rrf_score"],
        }
        for chunk in result["relevant_chunks"]
    ]

    return {
        "success": True,
        "question": result["question"],
        "rewritten_query": result["rewritten_query"],
        "answer": result["answer"],
        "status": result["status"],
        "retrieval_attempts": result["retrieval_attempts"],
        "retrieved_chunks": len(result["retrieved_chunks"]),
        "relevant_chunks": len(result["relevant_chunks"]),
        "retrieval_method": "hybrid_search",
        "corrective_rag": True,
        "sources": sources,
    }
