
from app.services.chunking import split_document_text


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

chunks = split_document_text(
    text=sample_text,
    document_id=document_id,
    metadata=metadata,
    chunk_size=100,
    chunk_overlap=20,
)

print("\nTotal chunks:", len(chunks))

for chunk in chunks:
    print("\n" + "=" * 50)
    print("Chunk ID:", chunk["chunk_id"])
    print("Text:", chunk["text"])
    print("Metadata:", chunk["metadata"])

# Verification
assert len(chunks) > 0
assert all(chunk["text"].strip() for chunk in chunks)
assert all(
    chunk["metadata"]["document_id"] == document_id
    for chunk in chunks
)

print("\nChunking test completed successfully!")
