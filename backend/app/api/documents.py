
import json
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.models import User
from app.api.dependencies import (
    get_current_user,
    require_permission,
)
from app.services.document_loader import (
    extract_document,
    SUPPORTED_FORMATS,
)
from app.services.chunking import split_document_text
from app.services.embedding import generate_embeddings
from app.services.vector_store import store_embeddings


router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Document Management"],
)

STORAGE_DIR = Path(__file__).resolve().parents[1] / "storage"
PROCESSED_DIR = STORAGE_DIR / "processed"

STORAGE_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(
        require_permission("document:upload")
    ),
):
    try:
        # 1. Validate authenticated user's department.
        department = current_user.department

        if current_user.department_id is None or department is None:
            raise HTTPException(
                status_code=403,
                detail="You must belong to a department to upload documents.",
            )

        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Filename is required.",
            )

        original_name = Path(file.filename).name
        extension = Path(original_name).suffix.lower()

        if extension not in SUPPORTED_FORMATS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file format.",
            )

        content = await file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size exceeds 10 MB.",
            )

        # 2. Extract document text.
        extracted = extract_document(original_name, content)

        document_id = str(uuid4())

        # 3. Add trusted department metadata.
        document_metadata = {
            **extracted["metadata"],
            "department_id": current_user.department_id,
            "department_name": department.name,
            "uploaded_by": current_user.id,
        }

        # 4. Generate chunks.
        chunks = split_document_text(
            text=extracted["text"],
            document_id=document_id,
            metadata=document_metadata,
            chunk_size=500,
            chunk_overlap=100,
        )

        # 5. Generate embeddings.
        embedded_chunks = generate_embeddings(chunks)

        # 6. Save original document.
        stored_filename = f"{document_id}{extension}"
        original_path = STORAGE_DIR / stored_filename
        original_path.write_bytes(content)

        # 7. Save processed chunks and embeddings.
        processed_path = PROCESSED_DIR / f"{document_id}.json"

        processed_data = {
            "document_id": document_id,
            "original_filename": original_name,
            "metadata": document_metadata,
            "total_chunks": len(embedded_chunks),
            "embedding_model": "BAAI/bge-small-en-v1.5",
            "embedding_dimensions": 384,
            "chunks": embedded_chunks,
        }

        with processed_path.open("w", encoding="utf-8") as json_file:
            json.dump(
                processed_data,
                json_file,
                ensure_ascii=False,
                indent=2,
            )

        # 8. Store embeddings in Qdrant.
        vector_storage = store_embeddings(embedded_chunks)

        return {
            "success": True,
            "message": "Document uploaded and processed successfully.",
            "document_id": document_id,
            "stored_filename": stored_filename,
            "metadata": document_metadata,
            "total_chunks": len(embedded_chunks),
            "embedding_dimensions": 384,
            "processed_file": str(processed_path),
            "vector_storage": vector_storage,
        }

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail="Could not save the document or processed data.",
        ) from exc

    finally:
        await file.close()
