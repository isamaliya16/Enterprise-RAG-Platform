import json
import logging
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
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import get_db
from app.models import User, Department, Document
from app.api.dependencies import require_permission

from app.services.document_loader import (
    extract_document,
    SUPPORTED_FORMATS,
)
from app.services.chunking import split_document_text
from app.services.embedding import generate_embeddings
from app.services.dependency_errors import DependencyUnavailable
from app.services.document_storage import get_document_storage, LocalDocumentStorage, StorageError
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
logger = logging.getLogger(__name__)


def document_records(db: Session):
    """Yield catalog records and existing local records without migrating them."""
    seen = set()
    for document in db.query(Document).all():
        seen.add(document.document_id)
        if document.status not in {"ready", "deleting"}:
            continue
        yield {
            "document_id": document.document_id,
            "original_filename": document.filename,
            "metadata": document.document_metadata,
            "total_chunks": document.document_metadata.get("total_chunks", 0),
            "object_key": document.object_key,
            "status": document.status,
        }
    for path in sorted(PROCESSED_DIR.glob("*.json")):
        if path.stem in seen:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and data.get("document_id") == path.stem:
            yield {**data, "_legacy_local": True}


@router.get("/")
def list_documents(
    current_user: User = Depends(
        require_permission("document:read")
    ),
    db: Session = Depends(get_db),
):
    is_admin = (
        current_user.role is not None
        and current_user.role.name.lower() == "admin"
    )

    documents = []

    for data in document_records(db):
        try:
            document_id = data.get("document_id")
            original_filename = data.get("original_filename")
            metadata = data.get("metadata") or {}

            if (
                not isinstance(document_id, str)
                or not document_id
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

            object_key = data.get("object_key", f"{document_id}{extension}")
            try:
                storage = LocalDocumentStorage(STORAGE_DIR) if data.get("_legacy_local") else get_document_storage(STORAGE_DIR)
                original_exists = storage.exists(object_key)
            except (OSError, StorageError):
                original_exists = None
                logger.warning("Document storage check unavailable for %s", document_id)

            documents.append({
                "document_id": document_id,
                "filename": original_filename,
                "file_type": extension.lstrip(".").upper(),
                "access_scope": access_scope or "legacy_restricted",
                "department_id": department_id,
                "department_name": metadata.get("department_name"),
                "uploaded_by": metadata.get("uploaded_by"),
                "total_chunks": data.get("total_chunks", 0),
                "original_exists": original_exists,
                **({"status": "deleting"} if data.get("status") == "deleting" else {}),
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
        storage = get_document_storage(STORAGE_DIR)
        catalog = Document(
            document_id=document_id, filename=original_name, object_key=stored_filename,
            department_id=department_id, department_name=document_metadata["department_name"],
            access_scope=access_scope, document_metadata={**document_metadata, "total_chunks": len(embedded_chunks)},
            status="processing",
        )
        db.add(catalog)
        db.commit()
        object_written = False
        vector_attempted = False
        stage = "object_write"
        try:
            storage.put(stored_filename, content)
            object_written = True
            stage = "indexing"
            vector_attempted = True
            vector_storage = store_embeddings(embedded_chunks)
            if not vector_storage.get("success"):
                raise StorageError("Document indexing is incomplete.")
            stage = "catalog_finalize"
            catalog.status = "ready"
            db.commit()

        except Exception:
            db.rollback()
            recovery = {"failed_stage": stage}
            if not object_written:
                # A failed remote PUT may have succeeded. Never delete an
                # object whose ownership has not been confirmed.
                recovery["object_write"] = "unconfirmed"
            # A failed final commit can have an unknown outcome. Keep the
            # stored object and vectors for reconciliation in that case.
            finalize_uncertain = stage == "catalog_finalize"
            vector_clean = not vector_attempted
            if finalize_uncertain:
                recovery["catalog_finalize"] = "unconfirmed"
                recovery["vector_cleanup"] = "pending"
                recovery["object_cleanup"] = "pending"
            elif vector_attempted:
                try:
                    result = delete_document_embeddings(
                        document_id, department_id=department_id, is_admin=is_admin,
                    )
                    vector_clean = isinstance(result, dict) and bool(result.get("success"))
                except Exception:
                    vector_clean = False
                if not vector_clean:
                    recovery["vector_cleanup"] = "pending"
                    logger.warning("Vector cleanup pending for document %s", document_id)
            if finalize_uncertain:
                logger.warning("Catalog finalization requires reconciliation for document %s", document_id)
            elif object_written and vector_clean:
                try:
                    storage.delete(stored_filename)
                except (OSError, StorageError):
                    recovery["object_cleanup"] = "pending"
                    logger.warning("Object cleanup pending for document %s", document_id)
            elif object_written:
                recovery["object_cleanup"] = "pending"
            try:
                catalog.status = "failed"
                catalog.document_metadata = {**catalog.document_metadata, "recovery": recovery}
                db.commit()
            except SQLAlchemyError:
                db.rollback()
                logger.error("Could not record upload recovery for document %s", document_id)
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

    except StorageError as exc:
        raise HTTPException(status_code=503, detail="Document processing is temporarily unavailable.") from exc

    except DependencyUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail="Document embedding is temporarily unavailable. Please try again later.",
        ) from exc

    finally:
        await file.close()

        

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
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
    catalog = db.get(Document, document_id)
    processed_path = PROCESSED_DIR / f"{document_id}.json"

    if catalog is None and not processed_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    # 4. Read and validate metadata.
    try:
        data = ({
            "document_id": catalog.document_id,
            "original_filename": catalog.filename,
            "metadata": catalog.document_metadata,
        } if catalog else json.loads(processed_path.read_text(encoding="utf-8")))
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

    if catalog is not None:
        catalog.status = "deleting"
        db.commit()
        try:
            vector_result = delete_document_embeddings(
                document_id, department_id=current_user.department_id, is_admin=is_admin,
            )
            if not vector_result.get("success"):
                raise StorageError("Document removal is incomplete.")
            get_document_storage(STORAGE_DIR).delete(catalog.object_key)
            db.delete(catalog)
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.warning("Document deletion remains pending for %s", document_id)
            raise HTTPException(status_code=500, detail="Document removal is incomplete. Please retry.") from exc
        return {"success": True, "message": "Document deleted successfully.",
                "document_id": document_id, "vector_status": vector_result.get("status"), "cleanup_pending": False}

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
