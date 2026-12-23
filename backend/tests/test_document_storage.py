import asyncio
import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api import documents
from app.models.document import Document
from app.services.document_storage import LocalDocumentStorage, R2DocumentStorage, StorageError
from app.services.dependency_errors import DependencyUnavailable
from fastapi import HTTPException


def test_local_storage_does_not_overwrite(tmp_path):
    storage = LocalDocumentStorage(tmp_path)
    storage.put("doc.txt", b"original")
    with pytest.raises(FileExistsError):
        storage.put("doc.txt", b"replacement")
    assert (tmp_path / "doc.txt").read_bytes() == b"original"
    assert storage.exists("doc.txt")
    storage.delete("doc.txt")
    assert not storage.exists("doc.txt")


def test_r2_uses_private_conditional_object_operations():
    client = Mock()
    storage = R2DocumentStorage(client, "test-bucket")
    storage.put("doc.txt", b"data")
    client.put_object.assert_called_once_with(
        Bucket="test-bucket", Key="doc.txt", Body=b"data", IfNoneMatch="*"
    )
    storage.delete("doc.txt")
    client.delete_object.assert_called_once_with(Bucket="test-bucket", Key="doc.txt")


def test_r2_failed_put_does_not_delete_an_existing_object():
    client = Mock()
    client.put_object.side_effect = OSError("simulated")
    storage = R2DocumentStorage(client, "test-bucket", (OSError,))
    with pytest.raises(StorageError):
        storage.put("existing.txt", b"data")
    client.delete_object.assert_not_called()


@pytest.fixture
def catalog_db(tmp_path, monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Document.__table__.create(engine)
    storage = LocalDocumentStorage(tmp_path)
    monkeypatch.setattr(documents, "get_document_storage", lambda root: storage)
    monkeypatch.setattr(documents, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(documents, "PROCESSED_DIR", tmp_path / "processed")
    monkeypatch.setattr(documents, "generate_embeddings", lambda chunks: chunks)
    monkeypatch.setattr(documents, "store_embeddings", lambda chunks: {"success": True})
    monkeypatch.setattr(documents, "delete_document_embeddings", lambda *a, **k: {"success": True})
    with Session(engine) as db:
        yield db, storage
    engine.dispose()


def test_catalog_upload_list_and_delete(catalog_db, monkeypatch):
    db, storage = catalog_db
    user = SimpleNamespace(id=1, role=SimpleNamespace(name="admin"), department_id=None)
    upload = UploadFile(filename="policy.txt", file=BytesIO(b"Annual leave policy."))
    result = asyncio.run(documents.upload_document(upload, "company", None, db, user))
    record = db.get(Document, result["document_id"])
    assert record.status == "ready"
    assert storage.exists(record.object_key)
    listing = documents.list_documents(user, db)
    assert listing["documents"][0]["filename"] == "policy.txt"
    monkeypatch.setattr(documents, "delete_document_embeddings", lambda *a, **k: {"success": True})
    documents.delete_document(result["document_id"], db, user)
    assert db.get(Document, result["document_id"]) is None
    assert not storage.exists(result["stored_filename"])


def test_failed_upload_preserves_existing_objects(catalog_db, monkeypatch, tmp_path):
    db, storage = catalog_db
    storage.put("existing.txt", b"keep")
    user = SimpleNamespace(id=1, role=SimpleNamespace(name="admin"), department_id=None)
    monkeypatch.setattr(documents, "store_embeddings", Mock(side_effect=OSError("simulated")))
    upload = UploadFile(filename="policy.txt", file=BytesIO(b"Annual leave policy."))
    with pytest.raises(HTTPException):
        asyncio.run(documents.upload_document(upload, "company", None, db, user))
    assert (tmp_path / "existing.txt").read_bytes() == b"keep"
    assert db.query(Document).one().status == "failed"


def test_upload_reports_embedding_unavailable_before_writing(catalog_db, monkeypatch):
    db, storage = catalog_db
    monkeypatch.setattr(documents, "generate_embeddings", Mock(side_effect=DependencyUnavailable("embedding")))
    user = SimpleNamespace(id=1, role=SimpleNamespace(name="admin"), department_id=None)
    upload = UploadFile(filename="policy.txt", file=BytesIO(b"Annual leave policy."))
    with pytest.raises(HTTPException) as error:
        asyncio.run(documents.upload_document(upload, "company", None, db, user))
    assert error.value.status_code == 503
    assert db.query(Document).count() == 0


def test_catalog_updates_and_failed_deletion_can_be_retried(catalog_db, monkeypatch):
    db, storage = catalog_db
    user = SimpleNamespace(id=1, role=SimpleNamespace(name="admin"), department_id=None)
    upload = UploadFile(filename="policy.txt", file=BytesIO(b"Annual leave policy."))
    result = asyncio.run(documents.upload_document(upload, "company", None, db, user))
    record = db.get(Document, result["document_id"])
    record.filename = "updated.txt"
    db.commit()
    monkeypatch.setattr(storage, "delete", Mock(side_effect=OSError("simulated")))
    with pytest.raises(HTTPException):
        documents.delete_document(record.document_id, db, user)
    assert db.get(Document, result["document_id"]).status == "deleting"
    listing = documents.list_documents(user, db)
    assert listing["documents"][0]["status"] == "deleting"
    monkeypatch.setattr(storage, "delete", LocalDocumentStorage.delete.__get__(storage))
    documents.delete_document(result["document_id"], db, user)
    assert db.get(Document, result["document_id"]) is None


def test_ambiguous_r2_write_preserves_object_and_recovery(catalog_db, monkeypatch):
    db, _ = catalog_db
    objects = {}
    client = Mock()

    def put_object(**kwargs):
        objects[kwargs["Key"]] = kwargs["Body"]
        raise OSError("simulated timeout")

    client.put_object.side_effect = put_object
    storage = R2DocumentStorage(client, "test-bucket", (OSError,))
    monkeypatch.setattr(documents, "get_document_storage", lambda root: storage)
    user = SimpleNamespace(id=1, role=SimpleNamespace(name="admin"), department_id=None)
    upload = UploadFile(filename="policy.txt", file=BytesIO(b"Annual leave policy."))
    with pytest.raises(HTTPException) as error:
        asyncio.run(documents.upload_document(upload, "company", None, db, user))
    assert error.value.status_code == 503
    record = db.query(Document).one()
    assert record.status == "failed"
    assert record.document_metadata["recovery"]["object_write"] == "unconfirmed"
    assert objects[record.object_key] == b"Annual leave policy."
    client.delete_object.assert_not_called()


def test_failed_vector_cleanup_preserves_original(catalog_db, monkeypatch):
    db, storage = catalog_db
    user = SimpleNamespace(id=1, role=SimpleNamespace(name="admin"), department_id=None)
    monkeypatch.setattr(documents, "store_embeddings", Mock(side_effect=OSError("index failure")))
    monkeypatch.setattr(documents, "delete_document_embeddings", Mock(return_value={"success": False}))
    upload = UploadFile(filename="policy.txt", file=BytesIO(b"Annual leave policy."))
    with pytest.raises(HTTPException):
        asyncio.run(documents.upload_document(upload, "company", None, db, user))
    record = db.query(Document).one()
    assert record.status == "failed"
    assert record.document_metadata["recovery"]["vector_cleanup"] == "pending"
    assert storage.exists(record.object_key)


def test_object_cleanup_failure_is_recorded(catalog_db, monkeypatch):
    db, storage = catalog_db
    user = SimpleNamespace(id=1, role=SimpleNamespace(name="admin"), department_id=None)
    monkeypatch.setattr(documents, "store_embeddings", Mock(side_effect=OSError("index failure")))
    monkeypatch.setattr(storage, "delete", Mock(side_effect=OSError("cleanup failure")))
    upload = UploadFile(filename="policy.txt", file=BytesIO(b"Annual leave policy."))
    with pytest.raises(HTTPException):
        asyncio.run(documents.upload_document(upload, "company", None, db, user))
    record = db.query(Document).one()
    assert record.document_metadata["recovery"]["object_cleanup"] == "pending"
    assert storage.exists(record.object_key)


def test_listing_preserves_legacy_and_tolerates_r2_check_failure(catalog_db, monkeypatch, tmp_path):
    db, _ = catalog_db
    processed = tmp_path / "processed"
    processed.mkdir()
    legacy = {"document_id": "legacy", "original_filename": "old.txt",
              "metadata": {"access_scope": "company"}}
    (processed / "legacy.json").write_text(json.dumps(legacy), encoding="utf-8")
    (tmp_path / "legacy.txt").write_bytes(b"legacy")
    db.add(Document(document_id="new", filename="new.txt", object_key="new.txt",
                    access_scope="company", document_metadata={"access_scope": "company"}, status="ready"))
    db.commit()
    client = Mock()
    client.head_object.side_effect = OSError("unavailable")
    r2 = R2DocumentStorage(client, "test-bucket", (OSError,))
    monkeypatch.setattr(documents, "get_document_storage", lambda root: r2)
    user = SimpleNamespace(id=1, role=SimpleNamespace(name="admin"), department_id=None)
    listing = {item["document_id"]: item for item in documents.list_documents(user, db)["documents"]}
    assert listing["legacy"]["original_exists"] is True
    assert listing["new"]["original_exists"] is None
    assert (processed / "legacy.json").exists()
