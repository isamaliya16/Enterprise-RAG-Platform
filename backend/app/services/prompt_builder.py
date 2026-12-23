
import re


def validate_source_references(answer: str, retrieved_chunks: list[dict]) -> str:
    """Remove source markers that do not refer to supplied context."""
    source_ids = {
        index
        for index, chunk in enumerate(retrieved_chunks, start=1)
        if isinstance(chunk.get("text"), str) and chunk["text"].strip()
    }

    def replace_reference(match: re.Match) -> str:
        return match.group(0) if int(match.group(1)) in source_ids else ""

    return re.sub(r"\[Source\s+(\d+)\]", replace_reference, answer, flags=re.IGNORECASE)


def build_rag_prompt(
    question: str,
    retrieved_chunks: list[dict],
) -> str:
    """
    Build a prompt using retrieved document chunks.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not retrieved_chunks:
        raise ValueError("No retrieved context available.")

    context_parts = []

    for index, chunk in enumerate(retrieved_chunks, start=1):
        text = chunk.get("text", "")

        if not text.strip():
            continue

        context_parts.append(
            f"[Source {index}]\n{text}"
        )

    if not context_parts:
        raise ValueError("Retrieved chunks contain no usable text.")

    context = "\n\n".join(context_parts)

    prompt = f"""
You are an Enterprise AI Knowledge Assistant.

Answer the user's question using ONLY the provided context.

Rules:
1. Do not invent information.
2. If the answer is not available in the context, say:
   "I could not find this information in the available documents."
3. Give clear and simple answers.
4. Do not use outside knowledge.
5. Keep the answer focused on the question.

Context:
{context}

User Question:
{question}

Answer:
"""

    return prompt.strip()
