
def precision_at_k(retrieved, relevant, k=5):
    """Fraction of top-k retrieved documents that are relevant."""
    if k <= 0:
        raise ValueError("k must be greater than 0")

    relevant = set(relevant)
    top_k = retrieved[:k]

    if not top_k:
        return 0.0

    relevant_count = sum(doc_id in relevant for doc_id in top_k)
    return relevant_count / len(top_k)


def recall_at_k(retrieved, relevant, k=5):
    """Fraction of relevant documents found in top-k results."""
    if k <= 0:
        raise ValueError("k must be greater than 0")

    relevant = set(relevant)

    if not relevant:
        return 0.0

    found = set(retrieved[:k]) & relevant
    return len(found) / len(relevant)


def reciprocal_rank(retrieved, relevant):
    """Reciprocal rank of the first relevant retrieved document."""
    relevant = set(relevant)

    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant:
            return 1.0 / rank

    return 0.0
