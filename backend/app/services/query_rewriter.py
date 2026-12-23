
from app.services.llm import generate_response


def rewrite_query(question: str) -> str:
    """
    Convert conversational questions into concise,
    search-friendly keyword queries.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    prompt = f"""
You are an expert search query optimizer.

Convert the user's conversational question into a
short, standalone search query using important keywords.

Examples:

Input: How many leaves do I get?
Output: Employee annual paid leave entitlement

Input: Can employees work remotely?
Output: Employee work from home policy

Input: Who must approve employee leave requests?
Output: Employee leave approval authority

Input: How many days can employees work from home?
Output: Weekly work from home allowance for employees

STRICT RULES:
- Convert questions into keyword-based search queries.
- Do not answer the question.
- Preserve names, numbers and important details.
- Do not invent facts.
- Return only the rewritten query.
- Do not include explanations.

User Question: {question}

Search Query:
"""

    try:
        rewritten_query = generate_response(prompt)

        rewritten_query = rewritten_query.strip()
        rewritten_query = rewritten_query.strip('"').strip("'")
        if not rewritten_query.strip():
            return question.strip()
        rewritten_query = rewritten_query.splitlines()[0].strip()

        if not rewritten_query or len(rewritten_query) > 500:
            return question.strip()

        return rewritten_query

    except RuntimeError:
        return question.strip()
