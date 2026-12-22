import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.user import User


def log(
    db: Session,
    *,
    actor: User | None,
    action: str,
    entity_type: str | None = None,
    entity_id=None,
    before: dict | None = None,
    after: dict | None = None,
    ip: str | None = None,
    tenant_id: uuid.UUID | None = None,
) -> AuditLog:
    """Adds an audit row to the current transaction; the caller commits."""
    row = AuditLog(
        tenant_id=tenant_id or (actor.tenant_id if actor else None),
        actor_id=actor.id if actor else None,
        actor_role=actor.role if actor else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id else None,
        before=before,
        after=after,
        ip=ip,
    )
    db.add(row)
    return row


def query(db: Session, tenant_id: uuid.UUID, *, action: str | None = None, actor_id=None, entity_type: str | None = None):
    stmt = select(AuditLog).where(AuditLog.tenant_id == tenant_id).order_by(AuditLog.created_at.desc())
    if action:
        stmt = stmt.where(AuditLog.action.like(f"{action}%"))
    if actor_id:
        stmt = stmt.where(AuditLog.actor_id == actor_id)
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type)
    return stmt
