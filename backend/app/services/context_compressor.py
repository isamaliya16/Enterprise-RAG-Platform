
import re


STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were",
    "do", "does", "did", "how", "what", "who",
    "when", "where", "why", "can", "could",
    "would", "should", "i", "we", "you", "they",
    "he", "she", "it", "my", "our", "their",
    "me", "us", "to", "of", "in", "on", "for",
    "and", "or", "about", "please", "tell"
}


def tokenize(text: str) -> set[str]:
    """
    Convert text into lowercase keywords.
    """

    words = re.findall(r"\b[a-zA-Z0-9]+\b", text.lower())

    return {
        word for word in words
        if word not in STOP_WORDS
    }


def compress_chunk(
    question: str,
    chunk_text: str,
) -> str:
    """
    Keep sentences that contain relevant query keywords.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not chunk_text or not chunk_text.strip():
        return ""

    query_keywords = tokenize(question)

    if not query_keywords:
        return chunk_text.strip()

    sentences = re.split(
        r"(?<=[.!?])\s+",
        chunk_text.strip()
    )

    relevant_sentences = []

    for sentence in sentences:
        sentence_keywords = tokenize(sentence)

        overlap = query_keywords.intersection(
            sentence_keywords
        )

        if overlap:
            relevant_sentences.append(sentence)

    if not relevant_sentences:
        return chunk_text.strip()

    return " ".join(relevant_sentences)


def compress_retrieved_chunks(
    question: str,
    retrieved_chunks: list[dict],
) -> list[dict]:
    """
    Compress retrieved chunks while preserving metadata and scores.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    compressed_chunks = []

    for chunk in retrieved_chunks:

        original_text = chunk.get("text", "")

        compressed_text = compress_chunk(
            question=question,
            chunk_text=original_text,
        )

        if not compressed_text:
            continue

        compressed_chunk = {
            **chunk,
            "text": compressed_text,
            "original_text": original_text,
        }

        compressed_chunks.append(compressed_chunk)

    return compressed_chunks
