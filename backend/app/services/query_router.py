
from app.services.llm import generate_response


ALLOWED_ROUTES = {
    "document_search",
    "general_query",
    "unsupported",
}


def classify_query(question: str) -> str:
    """
    Classify a user question into a routing category.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    prompt = f"""
You are a query classification system for an
Enterprise AI Knowledge Assistant.

Classify the user's question into exactly ONE category.

Categories:

1. document_search
   Questions about company documents, employee policies,
   leave, attendance, salary rules, HR, company procedures,
   uploaded files, or organizational information.

2. general_query
   Normal general knowledge, programming, technology,
   educational, or other informational questions.

3. unsupported
   Empty, meaningless, or unintelligible requests that
   cannot be understood as a question.

Examples:

Question: How many paid leaves do employees receive?
Category: document_search

Question: Who approves employee leave requests?
Category: document_search

Question: Explain Python loops.
Category: general_query

Question: What is machine learning?
Category: general_query

Question: asdf xyz qwerty
Category: unsupported

STRICT RULES:
- Select only one category.
- Do not answer the question.
- Do not explain your decision.
- Return only the category name.

User Question: {question}

Category:
"""

    response = generate_response(prompt)

    result = response.strip().lower()

    # Extract a valid category from the model response.
    for route in ALLOWED_ROUTES:
        if result == route:
            return route

    # Safe fallback: search company documents.
    return "document_search"
