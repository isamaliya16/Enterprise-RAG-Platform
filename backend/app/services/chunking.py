
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_document_text(
    text: str,
    document_id: str,
    metadata: dict,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> list[dict]:

    if not text or not text.strip():
        raise ValueError("Document text cannot be empty.")

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "Chunk overlap must be non-negative and smaller than chunk size."
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )

    documents = splitter.create_documents([text])

    chunks = []

    for index, document in enumerate(documents):
        chunk_metadata = {
            **metadata,
            "document_id": document_id,
            "chunk_index": index,
            "start_index": document.metadata.get("start_index", 0),
        }

        chunks.append({
            "chunk_id": f"{document_id}_{index}",
            "text": document.page_content,
            "metadata": chunk_metadata,
        })

    return chunks
