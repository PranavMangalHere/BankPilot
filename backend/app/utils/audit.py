"""Audit trail. `record` joins the caller's transaction; pass commit=True on failure paths
that raise afterwards (the session would otherwise be discarded along with the row)."""
import logging

from sqlalchemy.orm import Session

from app.models.audit import AuditEvent

logger = logging.getLogger("bankpilot.audit")


def record(
    db: Session,
    actor_user_id: int | None,
    action: str,
    entity_type: str | None = None,
    entity_id: int | str | None = None,
    outcome: str = "success",
    detail: str | None = None,
    commit: bool = False,
) -> AuditEvent:
    event = AuditEvent(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        outcome=outcome,
        detail=detail[:200] if detail else None,
    )
    db.add(event)
    if commit:
        db.commit()
    logger.info(
        "audit action=%s outcome=%s actor=%s entity=%s:%s",
        action, outcome, actor_user_id, entity_type, entity_id,
    )
    return event
