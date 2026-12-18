import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.dependencies import get_current_user
from app.api import documents


def make_user(department_id=2):
    department = (
        SimpleNamespace(id=department_id, name="IT")
        if department_id is not None
        else None
    )

    return SimpleNamespace(
        id=101,
        department_id=department_id,
        department=department,
        role=SimpleNamespace(
            name="employee",
            permissions=[
                SimpleNamespace(name="document:read"),
                SimpleNamespace(name="document:upload"),
            ],
        ),
    )

@pytest.fixture
def client(tmp_path, monkeypatch):
    storage = tmp_path / "storage"
    processed = storage / "processed"

    storage.mkdir()
    processed.mkdir()

    monkeypatch.setattr(documents, "STORAGE_DIR", storage)
    monkeypatch.setattr(documents, "PROCESSED_DIR", processed)

    user = make_user()

    app.dependency_overrides[get_current_user] = lambda: user

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_list_documents_returns_only_department_documents(client):
    department_doc = {
        "document_id": "doc-it",
        "original_filename": "policy.txt",
        "metadata": {"department_id": 2, "department_name": "IT"},
        "total_chunks": 3,
    }

    other_department_doc = {
        "document_id": "doc-finance",
        "original_filename": "finance.txt",
        "metadata": {"department_id": 3},
        "total_chunks": 2,
    }

    (documents.PROCESSED_DIR / "doc-it.json").write_text(
        json.dumps(department_doc), encoding="utf-8"
    )

    (documents.PROCESSED_DIR / "doc-finance.json").write_text(
        json.dumps(other_department_doc), encoding="utf-8"
    )

    response = client.get("/api/v1/documents/")

    assert response.status_code == 200
    data = response.json()

    assert data["total_documents"] == 1
    assert data["documents"][0]["document_id"] == "doc-it"


def test_list_documents_denies_user_without_department(client):
    user = make_user(department_id=None)
    app.dependency_overrides[get_current_user] = lambda: user

    response = client.get("/api/v1/documents/")

    assert response.status_code == 403


def test_upload_rejects_unsupported_format(client):
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("malware.exe", b"test content", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file format."


def test_upload_rejects_empty_file(client):
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("empty.txt", b"", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is empty."


def test_upload_rejects_file_over_10_mb(client):
    content = b"x" * (documents.MAX_FILE_SIZE + 1)

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("large.txt", content, "text/plain")},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "File size exceeds 10 MB."


def test_successful_upload_uses_trusted_department_metadata(
    client, monkeypatch
):
    monkeypatch.setattr(
        documents,
        "extract_document",
        lambda filename, content: {
            "text": "Sample enterprise policy.",
            "metadata": {"department_id": 999, "source": "test"},
        },
    )

    monkeypatch.setattr(
        documents,
        "split_document_text",
        lambda **kwargs: [{"text": kwargs["text"]}],
    )

    monkeypatch.setattr(
        documents,
        "generate_embeddings",
        lambda chunks: [{"text": chunks[0]["text"], "embedding": [0.1] * 384}],
    )

    monkeypatch.setattr(
        documents,
        "store_embeddings",
        lambda chunks: {"success": True, "status": "stored"},
    )

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("sample.txt", b"Sample policy text.", "text/plain")},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["metadata"]["department_id"] == 2
    assert data["metadata"]["department_name"] == "IT"
    assert data["metadata"]["uploaded_by"] == 101
    assert data["total_chunks"] == 1

    assert (documents.STORAGE_DIR / data["stored_filename"]).is_file()
    assert (documents.PROCESSED_DIR / f'{data["document_id"]}.json').is_file()
