"""Shared fixtures: isolated SQLite DB, in-memory Qdrant, fake embeddings.

Tests never touch the real PostgreSQL, Qdrant, Ollama or storage folder.
"""

import hashlib
import os
import re

# Must be set before the app is imported.
os.environ.setdefault("SKIP_STARTUP_TASKS", "1")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_unused.db")
os.environ.setdefault("JWT_SECRET_KEY", "unit-test-secret-key-0123456789abcdef")

import numpy as np
import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.api import documents
from app.database.base import Base
from app.database.connection import get_db
from app.database.init_db import ensure_default_permissions
from app.main import app
from app.models import Department, Role, User
from app.services import embedding, vector_store
from app.services.security import hash_password

PASSWORD = "Passw0rd!!123"


class FakeEmbeddingModel:
    """Deterministic bag-of-words embedder (384 dims, normalised)."""

    device = "cpu"

    def _one(self, text):
        vector = np.zeros(384, dtype=np.float32)
        for word in re.findall(r"\w+", text.lower()):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 384] += 1.0
        norm = np.linalg.norm(vector)
        return vector / norm if norm else vector

    def encode(self, texts, normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True):
        if isinstance(texts, str):
            return self._one(texts)
        return np.stack([self._one(t) for t in texts])


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A complete isolated environment. Returns a namespace-like object."""

    # --- database
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    with Session() as db:
        for name in ("admin", "manager", "employee"):
            db.add(Role(name=name, description=name))
        db.flush()
        ensure_default_permissions(db)
        hr = Department(name="HR")
        finance = Department(name="Finance")
        db.add_all([hr, finance])
        db.flush()

        roles = {r.name: r for r in db.scalars(select(Role)).all()}

        def add_user(email, role, dept=None):
            db.add(
                User(
                    full_name=email.split("@")[0].title(),
                    email=email,
                    hashed_password=hash_password(PASSWORD),
                    role_id=roles[role].id,
                    department_id=dept.id if dept else None,
                )
            )

        add_user("admin@corp.com", "admin")
        add_user("hr@corp.com", "employee", hr)
        add_user("fin@corp.com", "employee", finance)
        add_user("nodept@corp.com", "employee")
        add_user("hrmanager@corp.com", "manager", hr)
        db.commit()
        hr_id, fin_id = hr.id, finance.id

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # --- storage
    storage = tmp_path / "storage"
    processed = storage / "processed"
    processed.mkdir(parents=True)
    monkeypatch.setattr(documents, "STORAGE_DIR", storage)
    monkeypatch.setattr(documents, "PROCESSED_DIR", processed)

    # --- in-memory Qdrant (close() is a no-op so data survives)
    shared = QdrantClient(":memory:")

    class Proxy:
        def __getattr__(self, name):
            return getattr(shared, name)

        def close(self):
            pass

    monkeypatch.setattr(vector_store, "get_qdrant_client", lambda: Proxy())

    # --- fake embedding model
    fake = FakeEmbeddingModel()
    monkeypatch.setattr(embedding, "load_embedding_model", lambda: fake)
    monkeypatch.setattr(vector_store, "load_embedding_model", lambda: fake)

    client = TestClient(app)

    class World:
        pass

    w = World()
    w.client = client
    w.Session = Session
    w.qdrant = shared
    w.hr_id = hr_id
    w.finance_id = fin_id
    w.processed = processed

    def login(email):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": PASSWORD},
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    w.login = login

    def upload(headers, filename, text, **form):
        return client.post(
            "/api/v1/documents/upload",
            headers=headers,
            files={"file": (filename, text.encode(), "text/plain")},
            data=form,
        )

    w.upload = upload

    yield w

    app.dependency_overrides.clear()
    engine.dispose()
