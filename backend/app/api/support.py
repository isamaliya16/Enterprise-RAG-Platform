"""Help Center support endpoints (any authenticated user)."""

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.connection import get_db
from app.models import Role, User
from app.services.audit import record_audit

router = APIRouter(
    prefix="/api/v1/support",
    tags=["Support"],
)


class IssueReport(BaseModel):
    category: Literal["login", "permissions", "documents", "chat", "other"]
    message: str = Field(min_length=10, max_length=1000)

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 10:
            raise ValueError("Please describe the issue in at least 10 characters.")
        return value


@router.get("/contacts")
def admin_contacts(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Name and email of active administrators (nothing else)."""
    admins = db.scalars(
        select(User)
        .join(User.role)
        .where(User.is_active.is_(True), func.lower(Role.name) == "admin")
        .order_by(User.full_name)
    ).all()

    return [{"full_name": a.full_name, "email": a.email} for a in admins]


@router.post("/report", status_code=201)
def report_issue(
    report: IssueReport,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Record an issue report. Administrators read it in the Audit Logs."""
    department = current_user.department.name if current_user.department else "none"

    record_audit(
        db,
        current_user,
        "support.issue_report",
        "support",
        report.category,
        f"[{report.category}] dept={department} | {report.message}",
    )

    return {"success": True, "message": "Your report was sent to the administrators."}
