
from app.services.context_compressor import (
    compress_chunk,
    compress_retrieved_chunks,
)


question = "How many paid leaves do employees receive?"

document_text = """
Employees receive 20 paid leaves every year.
Managers must approve employee leave requests.
Employees can work from home two days per week.
The company provides health insurance.
"""

print("\nCONTEXT COMPRESSION TEST")
print("=" * 60)

compressed = compress_chunk(
    question=question,
    chunk_text=document_text,
)

print("\nOriginal Context:")
print(document_text)

print("\nCompressed Context:")
print(compressed)

print("\nCompression Check:")

if "20 paid leaves" in compressed:
    print("Relevant information: PASSED")
else:
    print("Relevant information: FAILED")

if "health insurance" not in compressed:
    print("Irrelevant information removed: PASSED")
else:
    print("Irrelevant information removed: FAILED")


chunks = [
    {
        "text": document_text,
        "document_id": "test-document-001",
        "chunk_id": "test-document-001_0",
        "rrf_score": 0.03,
        "vector_score": 0.80,
        "bm25_score": 1.20,
    }
]

results = compress_retrieved_chunks(
    question=question,
    retrieved_chunks=chunks,
)

print("\nMetadata Preservation:")

if (
    len(results) == 1
    and results[0]["document_id"] == "test-document-001"
    and results[0]["rrf_score"] == 0.03
    and results[0]["original_text"] == document_text
):
    print("Metadata and original text: PASSED")
else:
    print("Metadata and original text: FAILED")

print("\n" + "=" * 60)
