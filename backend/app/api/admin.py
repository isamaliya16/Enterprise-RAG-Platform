"""Administration API (global administrators only).

Users and documents are managed through the existing /users and /documents
endpoints. This router adds what the Administration panel was missing:
system overview + health, departments, roles & permissions, audit logs.
"""

from importlib.metadata import metadata
import json
import os
import shutil

import requests
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.api import documents as documents_module
from app.database.connection import get_db
from app.models import AuditLog, Department, Permission, Role, User
from app.services.audit import record_audit

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Administration"],
)

# The admin role must always keep these, or admins could lock themselves out.
PROTECTED_ADMIN_PERMISSIONS = {
    "user:manage",
    "role:manage",
    "department:manage",
    "audit:read",
    "document:read",
    "document:upload",
    "document:delete",
    "chat:use",
}


# --------------------------------------------------------------------- health
def _check_database(db: Session) -> dict:
    try:
        db.execute(select(1))
        return {"status": "ok", "detail": "PostgreSQL reachable"}
    except Exception:
        return {"status": "down", "detail": "Database query failed"}


def _check_qdrant() -> dict:
    try:
        from app.services.vector_store import get_collection_info

        info = get_collection_info()
        return {
            "status": "ok",
            "detail": f"{info['points_count']} vector points indexed",
            "points_count": info["points_count"],
        }
    except Exception:
        return {
            "status": "down",
            "detail": "Qdrant unreachable or collection missing",
        }


def _check_ollama() -> dict:
    try:
        from app.services.llm import OLLAMA_BASE_URL, OLLAMA_MODEL

        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        response.raise_for_status()

        names = [m.get("name", "") for m in response.json().get("models", [])]
        base = OLLAMA_MODEL.split(":")[0]
        available = OLLAMA_MODEL in names or any(n.split(":")[0] == base for n in names)

        if not available:
            return {
                "status": "degraded",
                "detail": f"Ollama is running but model '{OLLAMA_MODEL}' is not installed",
            }

        return {"status": "ok", "detail": f"Model '{OLLAMA_MODEL}' available"}
    except Exception:
        return {"status": "down", "detail": "Ollama unreachable"}


def _check_storage() -> dict:
    from app.services.document_storage import R2DocumentStorage, StorageError, get_document_storage

    try:
        if isinstance(get_document_storage(documents_module.STORAGE_DIR), R2DocumentStorage):
            return {"status": "configured", "detail": "R2 configured; connectivity not checked"}
        usage = shutil.disk_usage(documents_module.STORAGE_DIR)
        free_gb = usage.free / (1024 ** 3)
        writable = os.access(documents_module.STORAGE_DIR, os.W_OK)
        return {
            "status": "ok" if writable else "down",
            "detail": f"{free_gb:.1f} GB free" + ("" if writable else ", not writable"),
        }
    except (OSError, StorageError):
        return {"status": "down", "detail": "Storage unavailable"}


def _document_counts(db: Session) -> dict:
    counts = {"total": 0, "company": 0, "department": 0, "unassigned": 0}

    for data in documents_module.document_records(db):
        counts["total"] += 1
        metadata = data.get("metadata") or {}
        level = metadata.get("access_scope", metadata.get("access_level"))

        if level == "company":
            counts["company"] += 1
        elif level == "department":
            counts["department"] += 1
        else:
            counts["unassigned"] += 1

    return counts


@router.get("/overview")
def system_overview(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    total_users = db.scalar(select(func.count(User.id))) or 0
    active_users = db.scalar(
        select(func.count(User.id)).where(User.is_active.is_(True))
    ) or 0

    role_rows = db.execute(
        select(Role.name, func.count(User.id))
        .join(User, User.role_id == Role.id, isouter=True)
        .group_by(Role.name)
        .order_by(Role.name)
    ).all()

    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "inactive": total_users - active_users,
            "by_role": {name: count for name, count in role_rows},
        },
        "departments": db.scalar(select(func.count(Department.id))) or 0,
        "documents": _document_counts(db),
        "audit_events": db.scalar(select(func.count(AuditLog.id))) or 0,
        "health": {
            "database": _check_database(db),
            "qdrant": _check_qdrant(),
            "ollama": _check_ollama(),
            "storage": _check_storage(),
        },
    }


# ---------------------------------------------------------------- departments
class DepartmentPayload(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=255)


def _department_dict(department: Department, user_count: int, doc_count: int = 0):
    return {
        "id": department.id,
        "name": department.name,
        "description": department.description,
        "user_count": user_count,
        "document_count": doc_count,
    }


def _documents_per_department(db: Session) -> dict[int, int]:
    result: dict[int, int] = {}

    for data in documents_module.document_records(db):
        meta = data.get("metadata") or {}
        access_scope = meta.get("access_scope", meta.get("access_level"))

        if access_scope == "department" and meta.get("department_id"):
            result[meta["department_id"]] = result.get(meta["department_id"], 0) + 1

    return result


@router.get("/departments")
def list_departments(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    rows = db.execute(
        select(Department, func.count(User.id))
        .join(User, User.department_id == Department.id, isouter=True)
        .group_by(Department.id)
        .order_by(Department.name)
    ).all()

    docs = _documents_per_department(db)

    return [_department_dict(d, c, docs.get(d.id, 0)) for d, c in rows]


@router.post("/departments", status_code=201)
def create_department(
    payload: DepartmentPayload,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    name = payload.name.strip()

    if db.scalar(select(Department).where(func.lower(Department.name) == name.lower())):
        raise HTTPException(status_code=409, detail="A department with this name already exists.")

    department = Department(name=name, description=(payload.description or "").strip() or None)
    db.add(department)
    db.commit()
    db.refresh(department)

    record_audit(db, admin, "department.create", "department", department.id, name)
    return _department_dict(department, 0)


@router.patch("/departments/{department_id}")
def update_department(
    department_id: int,
    payload: DepartmentPayload,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    department = db.get(Department, department_id)

    if department is None:
        raise HTTPException(status_code=404, detail="Department not found.")

    name = payload.name.strip()
    clash = db.scalar(
        select(Department).where(
            func.lower(Department.name) == name.lower(),
            Department.id != department_id,
        )
    )

    if clash:
        raise HTTPException(status_code=409, detail="A department with this name already exists.")

    old_name = department.name
    department.name = name
    department.description = (payload.description or "").strip() or None
    db.commit()

    record_audit(db, admin, "department.update", "department", department_id, f"{old_name} -> {name}")

    count = db.scalar(select(func.count(User.id)).where(User.department_id == department_id)) or 0
    return _department_dict(department, count)


@router.delete("/departments/{department_id}")
def delete_department(
    department_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    department = db.get(Department, department_id)

    if department is None:
        raise HTTPException(status_code=404, detail="Department not found.")

    users = db.scalar(select(func.count(User.id)).where(User.department_id == department_id)) or 0

    if users:
        raise HTTPException(
            status_code=409,
            detail=f"{users} user(s) belong to this department. Reassign them first.",
        )

    docs = _documents_per_department(db).get(department_id, 0)

    if docs:
        raise HTTPException(
            status_code=409,
            detail=f"{docs} document(s) belong to this department. Move or delete them first.",
        )

    name = department.name
    db.delete(department)
    db.commit()

    record_audit(db, admin, "department.delete", "department", department_id, name)
    return {"success": True}


# ------------------------------------------------------- roles & permissions
class RolePermissionsPayload(BaseModel):
    permission_ids: list[int]


@router.get("/roles")
def list_roles(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    roles = db.scalars(select(Role).order_by(Role.id)).all()
    permissions = db.scalars(select(Permission).order_by(Permission.name)).all()

    counts = dict(
        db.execute(select(User.role_id, func.count(User.id)).group_by(User.role_id)).all()
    )

    return {
        "roles": [
            {
                "id": role.id,
                "name": role.name,
                "description": role.description,
                "user_count": counts.get(role.id, 0),
                "permission_ids": sorted(p.id for p in role.permissions),
            }
            for role in roles
        ],
        "permissions": [
            {"id": p.id, "name": p.name, "description": p.description}
            for p in permissions
        ],
    }


@router.put("/roles/{role_id}/permissions")
def set_role_permissions(
    role_id: int,
    payload: RolePermissionsPayload,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    role = db.get(Role, role_id)

    if role is None:
        raise HTTPException(status_code=404, detail="Role not found.")

    wanted_ids = set(payload.permission_ids)
    permissions = db.scalars(
        select(Permission).where(Permission.id.in_(wanted_ids))
    ).all() if wanted_ids else []

    if len(permissions) != len(wanted_ids):
        raise HTTPException(status_code=404, detail="One or more permissions do not exist.")

    new_names = {p.name for p in permissions}

    if role.name.lower() == "admin":
        missing = ({p.name for p in role.permissions} & PROTECTED_ADMIN_PERMISSIONS) - new_names

        if missing:
            raise HTTPException(
                status_code=400,
                detail="The admin role must keep: " + ", ".join(sorted(missing)),
            )

    before = {p.name for p in role.permissions}
    role.permissions = list(permissions)
    db.commit()

    record_audit(
        db,
        admin,
        "role.permissions_update",
        "role",
        role_id,
        f"{role.name}: +{sorted(new_names - before)} -{sorted(before - new_names)}",
    )

    return {
        "id": role.id,
        "name": role.name,
        "permission_ids": sorted(p.id for p in role.permissions),
    }


# ------------------------------------------------------------------ audit log
@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    action: str | None = Query(default=None, max_length=100),
    search: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    query = select(AuditLog)
    count_query = select(func.count(AuditLog.id))

    if action:
        query = query.where(AuditLog.action == action)
        count_query = count_query.where(AuditLog.action == action)

    if search:
        like = f"%{search.strip()}%"
        condition = or_(
            AuditLog.actor_email.ilike(like),
            AuditLog.details.ilike(like),
            AuditLog.action.ilike(like),
        )
        query = query.where(condition)
        count_query = count_query.where(condition)

    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    actions = db.scalars(select(AuditLog.action).distinct().order_by(AuditLog.action)).all()

    return {
        "total": total,
        "actions": actions,
        "items": [
            {
                "id": row.id,
                "actor_id": row.actor_id,
                "actor_email": row.actor_email,
                "action": row.action,
                "target_type": row.target_type,
                "target_id": row.target_id,
                "details": row.details,
                "created_at": row.created_at,
            }
            for row in rows
        ],
    }
