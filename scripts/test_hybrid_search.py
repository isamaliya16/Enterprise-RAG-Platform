
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.vector_store import (
    search_similar_chunks,
    search_hybrid_chunks,
)

# IT employee security context
DEPARTMENT_ID = 2
IS_ADMIN = False

queries = [
    "How many paid leaves do employees receive?",
    "How many days can employees work from home?",
    "What is the company's annual revenue?",
    "20 paid leaves",
]

for query in queries:
    print("\n" + "=" * 70)
    print(f"QUERY: {query}")
    print("=" * 70)

    print("\n--- DEPARTMENT-FILTERED VECTOR SEARCH ---")

    vector_results = search_similar_chunks(
        query=query,
        limit=5,
        score_threshold=0.60,
        department_id=DEPARTMENT_ID,
        is_admin=IS_ADMIN,
    )

    print("Vector results:", len(vector_results))

    for index, result in enumerate(vector_results, start=1):
        print(f"{index}. Score: {result['score']:.4f}")
        print("   Text:", result["text"])

    print("\n--- DEPARTMENT-FILTERED HYBRID SEARCH ---")

    hybrid_results = search_hybrid_chunks(
        query=query,
        limit=5,
        department_id=DEPARTMENT_ID,
        is_admin=IS_ADMIN,
    )

    print("Hybrid results:", len(hybrid_results))

    for index, result in enumerate(hybrid_results, start=1):
        print(f"{index}. RRF: {result['rrf_score']:.4f}")
        print("   Text:", result["text"])

    # Security assertion
    assert all(
        result.get("metadata", {}).get("department_id") == DEPARTMENT_ID
        or result.get("department_id") == DEPARTMENT_ID
        for result in hybrid_results
    ), "Cross-department result detected!"

print("\nSECURE HYBRID SEARCH TEST COMPLETED")
