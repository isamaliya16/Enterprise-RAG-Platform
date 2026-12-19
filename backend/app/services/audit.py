import logging

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog

logger = logging.getLogger(__name__)


def record_audit(
    db: Session,
    actor,
    action: str,
    target_type: str | None = None,
    target_id=None,
    details: str | None = None,
) -> None:
    """Best-effort audit entry. Never raises and never stores secrets.

    Uses its own commit so a failure here cannot break the user's request.
    """
    try:
        db.add(
            AuditLog(
                actor_id=getattr(actor, "id", None),
                actor_email=getattr(actor, "email", None),
                action=action,
                target_type=target_type,
                target_id=None if target_id is None else str(target_id),
                details=(details or "")[:1000] or None,
            )
        )
        db.commit()
    except Exception:  # pragma: no cover - defensive
        db.rollback()
        logger.warning("Could not write audit log for action %s", action)
