
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services.vector_store import search_similar_chunks

DEPARTMENT_ID = 2
IS_ADMIN = False

query = "What is the company remote work policy?"

print("Search query:", query)

results = search_similar_chunks(
    query=query,
    limit=5,
    department_id=DEPARTMENT_ID,
    is_admin=IS_ADMIN,
)

print("\nDepartment-filtered search results:", len(results))

for index, result in enumerate(results, start=1):
    print(f"\nResult {index}")
    print("Score:", round(result["score"], 4))
    print("Text:", result["text"])
    print("Document ID:", result["document_id"])

# Current legacy documents have no department metadata.
assert len(results) == 0, (
    "Unexpected results: verify department metadata and access filtering."
)

print("\nQDRANT DEPARTMENT SECURITY TEST: PASSED")
