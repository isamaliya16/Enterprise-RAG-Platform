
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(PROJECT_ROOT / "backend"),
)

from app.services.chunking import split_document_text
from app.services.embedding import generate_embeddings

from app.services.vector_store import (
    store_embeddings,
    get_collection_info,
)


sample_text = """
Company Work From Home Policy.

Employees can work from home two days per week.

Employees must obtain manager approval.

Working hours are from 9 AM to 6 PM.
"""

document_id = "qdrant-test-document-001"

metadata = {
    "filename": "qdrant_test_policy.txt",
    "file_type": "txt",
}

print("Generating document chunks...")

chunks = split_document_text(
    text=sample_text,
    document_id=document_id,
    metadata=metadata,
    chunk_size=100,
    chunk_overlap=20,
)

print("Total chunks:", len(chunks))

print("\nGenerating embeddings...")

embedded_chunks = generate_embeddings(chunks)

print("\nStoring embeddings in Qdrant...")

result = store_embeddings(embedded_chunks)

print(result)

print("\nChecking collection information...")

info = get_collection_info()

print(info)

assert result["success"] is True
assert result["stored_points"] == len(chunks)
assert info["points_count"] >= len(chunks)

print("\nQdrant embedding storage test: PASSED!")
