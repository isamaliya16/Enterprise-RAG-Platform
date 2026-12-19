import json
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models import User, Department
from app.api.dependencies import require_permission

from app.services.document_loader import (
    extract_document,
    SUPPORTED_FORMATS,
)
from app.services.chunking import split_document_text
from app.services.embedding import generate_embeddings
from app.services.vector_store import (
    store_embeddings,
    delete_document_embeddings,
)

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Document Management"],
)

STORAGE_DIR = Path(__file__).resolve().parents[1] / "storage"
PROCESSED_DIR = STORAGE_DIR / "processed"

STORAGE_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024


@router.get("/")
def list_documents(
    current_user: User = Depends(
        require_permission("document:read")
    ),
):
    is_admin = (
        current_user.role is not None
        and current_user.role.name.lower() == "admin"
    )

    documents = []

    for processed_path in sorted(PROCESSED_DIR.glob("*.json")):
        try:
            data = json.loads(
                processed_path.read_text(encoding="utf-8")
            )

            document_id = data.get("document_id")
            original_filename = data.get("original_filename")
            metadata = data.get("metadata") or {}

            if (
                not isinstance(document_id, str)
                or not document_id
                or processed_path.stem != document_id
            ):
                continue

            if not isinstance(original_filename, str):
                continue

            extension = Path(original_filename).suffix.lower()

            if extension not in SUPPORTED_FORMATS:
                continue

            access_scope = metadata.get("access_scope")
            department_id = metadata.get("department_id")

            if not is_admin:
                is_company_document = access_scope == "company"

                is_department_document = (
                    current_user.department_id is not None
                    and department_id == current_user.department_id
                )

                if not (
                    is_company_document
                    or is_department_document
                ):
                    continue

            original_path = STORAGE_DIR / f"{document_id}{extension}"

            documents.append({
                "document_id": document_id,
                "filename": original_filename,
                "file_type": extension.lstrip(".").upper(),
                "access_scope": access_scope or "legacy_restricted",
                "department_id": department_id,
                "department_name": metadata.get("department_name"),
                "uploaded_by": metadata.get("uploaded_by"),
                "total_chunks": data.get("total_chunks", 0),
                "original_exists": original_path.is_file(),
            })

        except (OSError, json.JSONDecodeError):
            continue

    return {
        "success": True,
        "total_documents": len(documents),
        "documents": documents,
    }


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    access_scope: str = Form("department"),
    department_id: int | None = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("document:upload")
    ),
):
    try:
        is_admin = (
            current_user.role is not None
            and current_user.role.name.lower() == "admin"
        )

        # Admin can choose the document access scope.
        if is_admin:

            if access_scope not in {"company", "department"}:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid document access scope.",
                )

            if access_scope == "company":
                department = None
                department_id = None

            else:
                if department_id is None:
                    raise HTTPException(
                        status_code=400,
                        detail="Select a department for this document.",
                    )

                department = db.get(Department, department_id)

                if department is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Selected department not found.",
                    )

        else:
            # Employees cannot upload company-wide documents.
            if current_user.department_id is None:
                raise HTTPException(
                    status_code=403,
                    detail="Your account must be assigned to a department.",
                )

            access_scope = "department"
            department_id = current_user.department_id
            department = current_user.department

            if department is None:
                raise HTTPException(
                    status_code=403,
                    detail="Your department is not configured.",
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

        extracted = extract_document(original_name, content)

        if not extracted.get("text", "").strip():
            raise HTTPException(
                status_code=422,
                detail="No readable text found in the document.",
            )

        document_id = str(uuid4())

        document_metadata = {
            **extracted["metadata"],
            "access_scope": access_scope,
            "department_id": department_id,
            "department_name": (
                department.name if department else None
            ),
            "uploaded_by": current_user.id,
        }

        chunks = split_document_text(
            text=extracted["text"],
            document_id=document_id,
            metadata=document_metadata,
            chunk_size=500,
            chunk_overlap=100,
        )

        embedded_chunks = generate_embeddings(chunks)

        stored_filename = f"{document_id}{extension}"
        original_path = STORAGE_DIR / stored_filename

        processed_path = PROCESSED_DIR / f"{document_id}.json"

        try:
            original_path.write_bytes(content)

            processed_data = {
                "document_id": document_id,
                "original_filename": original_name,
                "metadata": document_metadata,
                "total_chunks": len(embedded_chunks),
                "embedding_model": "BAAI/bge-small-en-v1.5",
                "embedding_dimensions": 384,
                "chunks": embedded_chunks,
            }

            with processed_path.open(
                "w",
                encoding="utf-8",
            ) as json_file:
                json.dump(
                    processed_data,
                    json_file,
                    ensure_ascii=False,
                    indent=2,
                )

            vector_storage = store_embeddings(embedded_chunks)

        except Exception:
            original_path.unlink(missing_ok=True)
            processed_path.unlink(missing_ok=True)
            raise

        return {
            "success": True,
            "message": "Document uploaded and processed successfully.",
            "document_id": document_id,
            "stored_filename": stored_filename,
            "metadata": document_metadata,
            "total_chunks": len(embedded_chunks),
            "embedding_dimensions": 384,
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

        

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    current_user: User = Depends(
        require_permission("document:delete")
    ),
):
    """Safely delete an authorized document and its Qdrant embeddings."""

    # 1. Validate document UUID.
    try:
        parsed_id = UUID(document_id)

        if str(parsed_id) != document_id:
            raise ValueError("Invalid UUID format.")

    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid document ID.",
        )

    # 2. Determine admin access.
    is_admin = (
        current_user.role is not None
        and current_user.role.name == "admin"
    )

    if not is_admin and current_user.department_id is None:
        raise HTTPException(
            status_code=403,
            detail="You must belong to a department to delete documents.",
        )

    # 3. Locate the processed document.
    processed_path = PROCESSED_DIR / f"{document_id}.json"

    if not processed_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    # 4. Read and validate metadata.
    try:
        data = json.loads(
            processed_path.read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=500,
            detail="Could not read document metadata.",
        ) from exc

    if not isinstance(data, dict):
        raise HTTPException(
            status_code=400,
            detail="Document metadata is invalid.",
        )

    if data.get("document_id") != document_id:
        raise HTTPException(
            status_code=400,
            detail="Document metadata is invalid.",
        )

    original_filename = data.get("original_filename")
    metadata = data.get("metadata")

    if (
        not isinstance(original_filename, str)
        or Path(original_filename).name != original_filename
        or not isinstance(metadata, dict)
    ):
        raise HTTPException(
            status_code=400,
            detail="Document metadata is invalid.",
        )

    extension = Path(original_filename).suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported document format.",
        )

    # 5. Enforce department ownership.
    if not is_admin:
        if metadata.get("department_id") != current_user.department_id:
            raise HTTPException(
                status_code=404,
                detail="Document not found.",
            )

    # 6. Prepare private temporary deletion storage.
    pending_dir = STORAGE_DIR / ".deletion_pending"

    original_path = STORAGE_DIR / f"{document_id}{extension}"

    staged_processed = pending_dir / f"{document_id}.json"
    staged_original = pending_dir / f"{document_id}{extension}"

    pending_files = [
        (processed_path, staged_processed),
        (original_path, staged_original),
    ]

    staged = []

    # 7. Move files to temporary storage.
    try:
        pending_dir.mkdir(parents=True, exist_ok=True)

        for source, destination in pending_files:
            if destination.exists():
                raise FileExistsError(
                    "A pending deletion record already exists."
                )

            if source.is_file():
                source.replace(destination)
                staged.append((source, destination))

    except OSError as exc:
        restoration_failed = False

        for source, destination in reversed(staged):
            try:
                if destination.exists():
                    destination.replace(source)
            except OSError:
                restoration_failed = True

        detail = (
            "File staging failed and recovery requires attention."
            if restoration_failed
            else "Could not stage document files. Original files were preserved."
        )

        raise HTTPException(
            status_code=500,
            detail=detail,
        ) from exc

    # 8. Delete only this document's Qdrant embeddings.
    try:
        vector_result = delete_document_embeddings(
            document_id,
            department_id=current_user.department_id,
            is_admin=is_admin,
        )

        if (
            not isinstance(vector_result, dict)
            or not vector_result.get("success")
        ):
            raise RuntimeError("Qdrant deletion was unsuccessful.")

    except Exception as exc:
        restoration_failed = False

        # Restore staged files if Qdrant deletion fails.
        for source, destination in reversed(staged):
            try:
                if destination.exists():
                    destination.replace(source)
            except OSError:
                restoration_failed = True

        detail = (
            "Qdrant deletion failed and file recovery requires attention."
            if restoration_failed
            else "Qdrant deletion failed. Document files were restored."
        )

        raise HTTPException(
            status_code=500,
            detail=detail,
        ) from exc

    # 9. Qdrant deletion succeeded. Remove staged files.
    cleanup_pending = False

    for _, destination in staged:
        try:
            if destination.is_file():
                destination.unlink()
        except OSError:
            cleanup_pending = True

    # 10. Return deletion status.
    return {
        "success": True,
        "message": (
            "Document deleted successfully."
            if not cleanup_pending
            else "Document removed from active storage and Qdrant. Temporary cleanup remains pending."
        ),
        "document_id": document_id,
        "vector_status": vector_result.get("status"),
        "cleanup_pending": cleanup_pending,
    }
