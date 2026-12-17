
from app.services.llm import generate_response


def evaluate_chunk_relevance(
    question: str,
    chunk_text: str,
) -> dict:
    """
    Evaluate whether a retrieved document chunk
    is relevant to the user's question.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not chunk_text or not chunk_text.strip():
        return {
            "relevant": False,
            "reason": "Empty document chunk.",
        }

    prompt = f"""
You are a document relevance evaluator.

Your task is to decide whether the document
contains information useful for answering the question.

Rules:
1. Mark RELEVANT only if the document contains
   information that helps answer the question.
2. Mark IRRELEVANT if the document discusses
   an unrelated topic.
3. Do not assume or invent information.

Question:
{question}

Document:
{chunk_text}

Respond with exactly one word:
RELEVANT or IRRELEVANT

Decision:
"""

    response = generate_response(prompt)
    decision = response.strip().upper()

    if decision.startswith("RELEVANT"):
        return {
            "relevant": True,
            "reason": "Document contains relevant information.",
        }

    return {
        "relevant": False,
        "reason": "Document was not identified as relevant.",
    }
