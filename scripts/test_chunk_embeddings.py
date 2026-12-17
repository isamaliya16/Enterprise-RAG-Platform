
import math
import sys
from pathlib import Path

# Make backend application modules accessible.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services.chunking import split_document_text
from app.services.embedding import generate_embeddings


sample_text = """
Company Work From Home Policy

Employees are allowed to work from home
for two days per week.

Employees must obtain manager approval
before requesting remote work.

Working hours are from 9 AM to 6 PM.

Employees must attend scheduled team meetings.
"""

document_id = "test-document-001"

metadata = {
    "filename": "company_policy.txt",
    "file_type": "txt",
}

# Step 1: Generate chunks.
chunks = split_document_text(
    text=sample_text,
    document_id=document_id,
    metadata=metadata,
    chunk_size=100,
    chunk_overlap=20,
)

print("Total chunks:", len(chunks))

# Step 2: Generate embeddings.
embedded_chunks = generate_embeddings(chunks)

print("\nTotal embedded chunks:", len(embedded_chunks))

# Step 3: Verify each embedding.
for item in embedded_chunks:
    vector = item["embedding"]

    assert len(vector) == 384
    assert all(math.isfinite(value) for value in vector)
    assert item["metadata"]["document_id"] == document_id

    print("\nChunk ID:", item["chunk_id"])
    print("Vector dimensions:", len(vector))
    print("First 5 values:", vector[:5])
    print("Document ID:", item["metadata"]["document_id"])

print("\nChunk embedding test completed successfully!")
