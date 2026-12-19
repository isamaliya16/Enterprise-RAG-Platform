"""End-to-end tests (real JWT login, real routes, real Qdrant filter logic).

Employee and Admin workflows are tested separately, as required.
"""

import json

from sqlalchemy import select

from app.agents import corrective_rag_graph
from app.models import AuditLog, Department, Role, User
from app.services import query_rewriter, relevance_evaluator, vector_store
from app.services.access import document_visible

LEAVE = "Employees receive 24 paid leave days per year."
SALARY = "Finance salary bands are confidential to the finance team."
QUESTION = "How many paid leave days do employees receive per year"


def search(world_user_dept, is_admin, query=QUESTION):
    return vector_store.search_hybrid_chunks(
        query,
        limit=10,
        vector_score_threshold=0.05,
        department_id=world_user_dept,
        is_admin=is_admin,
    )


def doc_ids(response):
    return {d["document_id"] for d in response.json()["documents"]}


# ----------------------------------------------------------------- pure rules
def test_document_visible_rules():
    company = {"access_level": "company"}
    dept = {"access_level": "department", "department_id": 2}

    assert document_visible(company, None, False)
    assert document_visible(dept, 2, False)
    assert not document_visible(dept, 3, False)
    assert not document_visible(dept, None, False)
    assert not document_visible({}, 2, False)          # legacy -> fail closed
    assert not document_visible({"access_level": "weird"}, 2, False)
    assert document_visible({}, None, True)            # admin sees all


# ------------------------------------------------------------- admin workflow
def test_admin_uploads_company_wide_without_personal_department(world):
    admin = world.login("admin@corp.com")

    response = world.upload(admin, "leave.txt", LEAVE, access_level="company")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["metadata"]["access_level"] == "company"
    assert body["metadata"]["department_id"] is None
    assert body["vector_storage"]["stored_points"] >= 1


def test_admin_default_is_company_wide(world):
    admin = world.login("admin@corp.com")
    response = world.upload(admin, "leave.txt", LEAVE)
    assert response.json()["metadata"]["access_level"] == "company"


def test_admin_department_upload_needs_valid_department(world):
    admin = world.login("admin@corp.com")

    missing = world.upload(admin, "a.txt", LEAVE, access_level="department")
    assert missing.status_code == 400

    unknown = world.upload(admin, "a.txt", LEAVE, access_level="department", department_id="999")
    assert unknown.status_code == 404

    ok = world.upload(admin, "a.txt", LEAVE, access_level="department", department_id=str(world.hr_id))
    assert ok.status_code == 200
    assert ok.json()["metadata"]["department_name"] == "HR"


def test_invalid_access_level_rejected(world):
    admin = world.login("admin@corp.com")
    assert world.upload(admin, "a.txt", LEAVE, access_level="public").status_code == 400


def test_uploaded_document_is_immediately_searchable(world):
    admin = world.login("admin@corp.com")
    world.upload(admin, "leave.txt", LEAVE, access_level="company")

    assert len(search(None, True)) == 1


# ----------------------------------------------------------- employee workflow
def test_company_wide_document_reaches_every_employee(world):
    admin = world.login("admin@corp.com")
    world.upload(admin, "leave.txt", LEAVE, access_level="company")

    for email, dept in (("hr@corp.com", world.hr_id), ("fin@corp.com", world.finance_id), ("nodept@corp.com", None)):
        headers = world.login(email)
        listing = world.client.get("/api/v1/documents/", headers=headers)
        assert listing.json()["total_documents"] == 1, email
        assert len(search(dept, False)) == 1, email


def test_department_document_is_isolated(world):
    admin = world.login("admin@corp.com")
    resp = world.upload(admin, "hr.txt", LEAVE, access_level="department", department_id=str(world.hr_id))
    doc_id = resp.json()["document_id"]

    assert doc_id in doc_ids(world.client.get("/api/v1/documents/", headers=world.login("hr@corp.com")))
    assert doc_id in doc_ids(world.client.get("/api/v1/documents/", headers=admin))
    assert doc_id not in doc_ids(world.client.get("/api/v1/documents/", headers=world.login("fin@corp.com")))
    assert doc_id not in doc_ids(world.client.get("/api/v1/documents/", headers=world.login("nodept@corp.com")))

    assert len(search(world.hr_id, False)) == 1
    assert search(world.finance_id, False) == []     # Qdrant-level isolation
    assert search(None, False) == []
    assert len(search(None, True)) == 1


def test_employee_cannot_upload_or_delete(world):
    headers = world.login("hr@corp.com")
    # employee role has no document:upload / document:delete
    assert world.upload(headers, "x.txt", LEAVE).status_code == 403

    admin = world.login("admin@corp.com")
    doc_id = world.upload(admin, "x.txt", LEAVE).json()["document_id"]
    assert world.client.delete(f"/api/v1/documents/{doc_id}", headers=headers).status_code == 403


def test_manager_can_only_upload_to_own_department(world):
    manager = world.login("hrmanager@corp.com")

    ok = world.upload(manager, "m.txt", LEAVE)
    assert ok.status_code == 200
    assert ok.json()["metadata"]["access_level"] == "department"
    assert ok.json()["metadata"]["department_id"] == world.hr_id

    assert world.upload(manager, "m.txt", LEAVE, access_level="company").status_code == 403
    assert world.upload(manager, "m.txt", LEAVE, department_id=str(world.finance_id)).status_code == 403
    # a client-supplied department can never override the real one
    forged = world.upload(manager, "m.txt", LEAVE, access_level="department", department_id=str(world.hr_id))
    assert forged.json()["metadata"]["department_id"] == world.hr_id


def test_unauthenticated_requests_are_rejected(world):
    assert world.client.get("/api/v1/documents/").status_code == 401
    assert world.client.post("/api/v1/chat/ask", json={"question": "hi"}).status_code == 401
    assert world.client.get("/api/v1/admin/overview").status_code == 401


# --------------------------------------------------------------- legacy docs
def test_legacy_documents_are_admin_only_until_assigned(world):
    from app.services.chunking import split_document_text
    from app.services.embedding import generate_embeddings

    legacy_id = "11111111-1111-4111-8111-111111111111"
    chunks = generate_embeddings(
        split_document_text(LEAVE, legacy_id, {"filename": "old.txt", "file_type": "txt"})
    )
    vector_store.store_embeddings(chunks)
    (world.processed / f"{legacy_id}.json").write_text(
        json.dumps({
            "document_id": legacy_id,
            "original_filename": "old.txt",
            "metadata": {"filename": "old.txt"},
            "total_chunks": 1,
            "chunks": chunks,
        }),
        encoding="utf-8",
    )

    employee = world.login("hr@corp.com")
    admin = world.login("admin@corp.com")

    assert legacy_id not in doc_ids(world.client.get("/api/v1/documents/", headers=employee))
    assert search(world.hr_id, False) == []
    assert legacy_id in doc_ids(world.client.get("/api/v1/documents/", headers=admin))

    # Employee cannot reassign it; admin can.
    url = f"/api/v1/documents/{legacy_id}/access"
    assert world.client.patch(url, headers=employee, json={"access_level": "company"}).status_code == 403

    changed = world.client.patch(url, headers=admin, json={"access_level": "company"})
    assert changed.status_code == 200, changed.text

    assert legacy_id in doc_ids(world.client.get("/api/v1/documents/", headers=employee))
    assert len(search(world.hr_id, False)) == 1      # Qdrant payload updated too


def test_admin_can_move_document_between_scopes(world):
    admin = world.login("admin@corp.com")
    doc_id = world.upload(admin, "p.txt", LEAVE, access_level="company").json()["document_id"]
    url = f"/api/v1/documents/{doc_id}/access"

    to_fin = world.client.patch(url, headers=admin, json={"access_level": "department", "department_id": world.finance_id})
    assert to_fin.status_code == 200
    assert search(world.hr_id, False) == []
    assert len(search(world.finance_id, False)) == 1

    assert world.client.patch(url, headers=admin, json={"access_level": "department"}).status_code == 400
    assert world.client.patch(url, headers=admin, json={"access_level": "nope"}).status_code == 400


def test_delete_removes_embeddings(world):
    admin = world.login("admin@corp.com")
    doc_id = world.upload(admin, "p.txt", LEAVE).json()["document_id"]

    assert world.client.delete(f"/api/v1/documents/{doc_id}", headers=admin).status_code == 200
    assert search(None, True) == []


# ---------------------------------------------------------------- RAG pipeline
def test_corrective_rag_answers_with_sources_for_employee(world, monkeypatch):
    admin = world.login("admin@corp.com")
    world.upload(admin, "leave_policy.txt", LEAVE, access_level="company")
    world.upload(admin, "salary.txt", SALARY, access_level="department", department_id=str(world.finance_id))

    monkeypatch.setattr(query_rewriter, "generate_response", lambda p: QUESTION)
    monkeypatch.setattr(relevance_evaluator, "generate_response", lambda p: "RELEVANT")
    monkeypatch.setattr(corrective_rag_graph, "generate_response", lambda p: "24 days per year.")

    result = corrective_rag_graph.run_corrective_rag(
        QUESTION, department_id=world.hr_id, is_admin=False, limit=5
    )

    assert result["status"] == "success"
    assert result["answer"] == "24 days per year."
    names = {s["filename"] for s in result["sources"]}
    assert names == {"leave_policy.txt"}                 # finance doc never leaks


def test_chat_endpoint_allows_employee_without_department(world, monkeypatch):
    captured = {}

    def fake_graph(**kwargs):
        captured.update(kwargs)
        return {"route": "document_search", "rag_result": {"answer": "ok", "sources": []}}

    monkeypatch.setattr("app.api.chat.run_routing_graph", fake_graph)

    response = world.client.post(
        "/api/v1/chat/ask",
        headers=world.login("nodept@corp.com"),
        json={"question": "leave policy?"},
    )

    assert response.status_code == 200
    assert captured["department_id"] is None
    assert captured["is_admin"] is False


# ------------------------------------------------------------------ users API
def test_admin_can_save_own_profile_without_lockout_error(world):
    admin = world.login("admin@corp.com")

    with world.Session() as db:
        me = db.scalar(select(User).where(User.email == "admin@corp.com"))
        admin_role_id, my_id = me.role_id, me.id

    # Same role + active resent (what the old UI always did) is now accepted.
    ok = world.client.patch(
        f"/api/v1/users/{my_id}",
        headers=admin,
        json={"role_id": admin_role_id, "is_active": True, "department_id": world.hr_id},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["department_name"] == "HR"

    # Real lockout attempts are still blocked.
    with world.Session() as db:
        employee_role = db.scalar(select(Role).where(Role.name == "employee")).id

    assert world.client.patch(f"/api/v1/users/{my_id}", headers=admin, json={"role_id": employee_role}).status_code == 400
    assert world.client.patch(f"/api/v1/users/{my_id}", headers=admin, json={"is_active": False}).status_code == 400


def test_employee_cannot_manage_users(world):
    employee = world.login("hr@corp.com")
    assert world.client.get("/api/v1/users/", headers=employee).status_code == 403
    assert world.client.patch("/api/v1/users/1", headers=employee, json={"is_active": False}).status_code == 403


# ------------------------------------------------------------------ admin API
ADMIN_GETS = ["/overview", "/departments", "/roles", "/audit-logs"]


def test_admin_api_forbidden_for_non_admins(world):
    for email in ("hr@corp.com", "hrmanager@corp.com", "nodept@corp.com"):
        headers = world.login(email)
        for path in ADMIN_GETS:
            assert world.client.get(f"/api/v1/admin{path}", headers=headers).status_code == 403, (email, path)
        assert world.client.post("/api/v1/admin/departments", headers=headers, json={"name": "Hack"}).status_code == 403
        assert world.client.put("/api/v1/admin/roles/1/permissions", headers=headers, json={"permission_ids": []}).status_code == 403


def test_admin_overview_and_health(world):
    admin = world.login("admin@corp.com")
    world.upload(admin, "a.txt", LEAVE, access_level="company")

    data = world.client.get("/api/v1/admin/overview", headers=admin).json()

    assert data["users"]["total"] == 5
    assert data["users"]["by_role"]["admin"] == 1
    assert data["documents"]["company"] == 1
    assert set(data["health"]) == {"database", "qdrant", "ollama", "storage"}
    assert data["health"]["database"]["status"] == "ok"


def test_department_management(world):
    admin = world.login("admin@corp.com")
    url = "/api/v1/admin/departments"

    created = world.client.post(url, headers=admin, json={"name": "Legal", "description": "Legal team"})
    assert created.status_code == 201
    new_id = created.json()["id"]

    assert world.client.post(url, headers=admin, json={"name": "legal"}).status_code == 409   # case-insensitive
    assert world.client.patch(f"{url}/{new_id}", headers=admin, json={"name": "Legal & Compliance"}).status_code == 200
    assert world.client.delete(f"{url}/{world.hr_id}", headers=admin).status_code == 409      # has users
    assert world.client.delete(f"{url}/{new_id}", headers=admin).status_code == 200
    assert world.client.delete(f"{url}/{new_id}", headers=admin).status_code == 404


def test_cannot_delete_department_that_owns_documents(world):
    admin = world.login("admin@corp.com")
    with world.Session() as db:
        db.add(Department(name="Empty"))
        db.commit()
        empty_id = db.scalar(select(Department).where(Department.name == "Empty")).id

    world.upload(admin, "d.txt", LEAVE, access_level="department", department_id=str(empty_id))
    assert world.client.delete(f"/api/v1/admin/departments/{empty_id}", headers=admin).status_code == 409


def test_role_permission_management_and_admin_protection(world):
    admin = world.login("admin@corp.com")
    data = world.client.get("/api/v1/admin/roles", headers=admin).json()
    roles = {r["name"]: r for r in data["roles"]}
    perms = {p["name"]: p["id"] for p in data["permissions"]}

    assert {"chat:use", "document:read", "user:manage", "audit:read"} <= set(perms)

    # Give employees upload permission, then verify it took effect.
    emp = roles["employee"]
    new_ids = sorted(set(emp["permission_ids"]) | {perms["document:upload"]})
    ok = world.client.put(f"/api/v1/admin/roles/{emp['id']}/permissions", headers=admin, json={"permission_ids": new_ids})
    assert ok.status_code == 200
    assert world.upload(world.login("hr@corp.com"), "e.txt", LEAVE).status_code == 200

    # Removing a critical permission from admin is refused.
    adm = roles["admin"]
    stripped = [i for i in adm["permission_ids"] if i != perms["user:manage"]]
    bad = world.client.put(f"/api/v1/admin/roles/{adm['id']}/permissions", headers=admin, json={"permission_ids": stripped})
    assert bad.status_code == 400

    assert world.client.put("/api/v1/admin/roles/999/permissions", headers=admin, json={"permission_ids": []}).status_code == 404
    assert world.client.put(f"/api/v1/admin/roles/{emp['id']}/permissions", headers=admin, json={"permission_ids": [99999]}).status_code == 404


def test_audit_log_records_actions_without_secrets(world):
    admin = world.login("admin@corp.com")
    world.upload(admin, "a.txt", LEAVE)
    world.client.post("/api/v1/auth/login", json={"email": "hr@corp.com", "password": "wrong-password-1"})

    logs = world.client.get("/api/v1/admin/audit-logs", headers=admin).json()
    actions = {item["action"] for item in logs["items"]}

    assert {"auth.login", "auth.login_failed", "document.upload"} <= actions
    assert "wrong-password-1" not in json.dumps(logs)

    filtered = world.client.get("/api/v1/admin/audit-logs?action=document.upload", headers=admin).json()
    assert filtered["total"] == 1

    assert world.client.get("/api/v1/admin/audit-logs?limit=0", headers=admin).status_code == 422


def test_permission_seeding_does_not_override_existing_choices(world):
    from app.database.init_db import ensure_default_permissions

    with world.Session() as db:
        # Administrator removed a permission from employees on purpose.
        employee = db.scalar(select(Role).where(Role.name == "employee"))
        employee.permissions = [p for p in employee.permissions if p.name != "chat:use"]
        db.commit()

        assert ensure_default_permissions(db) == []   # nothing new created
        db.commit()

        employee = db.scalar(select(Role).where(Role.name == "employee"))
        assert "chat:use" not in {p.name for p in employee.permissions}


# -------------------------------------------------------------------- support
def test_help_center_contacts_and_issue_report(world):
    employee = world.login("hr@corp.com")

    contacts = world.client.get("/api/v1/support/contacts", headers=employee)
    assert contacts.status_code == 200
    assert contacts.json() == [{"full_name": "Admin", "email": "admin@corp.com"}]

    sent = world.client.post(
        "/api/v1/support/report",
        headers=employee,
        json={"category": "documents", "message": "I cannot see the leave policy document."},
    )
    assert sent.status_code == 201

    too_short = world.client.post("/api/v1/support/report", headers=employee, json={"category": "chat", "message": "bad"})
    assert too_short.status_code == 422
    bad_category = world.client.post("/api/v1/support/report", headers=employee, json={"category": "x", "message": "long enough message"})
    assert bad_category.status_code == 422

    logs = world.client.get("/api/v1/admin/audit-logs?action=support.issue_report", headers=world.login("admin@corp.com")).json()
    assert logs["total"] == 1
    assert "leave policy" in logs["items"][0]["details"]
    assert logs["items"][0]["actor_email"] == "hr@corp.com"

    assert world.client.get("/api/v1/support/contacts").status_code == 401


# ------------------------------------------------------------- registration
def test_registration_can_be_limited_to_company_email_domains(world, monkeypatch):
    body = {"full_name": "New Person", "password": "Passw0rd!!123"}

    # Unset: unchanged behaviour (open registration).
    monkeypatch.delenv("ALLOWED_EMAIL_DOMAINS", raising=False)
    assert world.client.post("/api/v1/auth/register", json={**body, "email": "open@gmail.com"}).status_code == 201

    monkeypatch.setenv("ALLOWED_EMAIL_DOMAINS", "corp.com, @sub.corp.com")
    blocked = world.client.post("/api/v1/auth/register", json={**body, "email": "stranger@gmail.com"})
    assert blocked.status_code == 403
    assert world.client.post("/api/v1/auth/register", json={**body, "email": "ok@corp.com"}).status_code == 201
    assert world.client.post("/api/v1/auth/register", json={**body, "email": "ok2@SUB.corp.com"}).status_code == 201
