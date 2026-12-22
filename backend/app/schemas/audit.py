import uuid
from datetime import datetime

from app.schemas import ORMModel


class AuditOut(ORMModel):
    id: uuid.UUID
    tenant_id: uuid.UUID | None
    actor_id: uuid.UUID | None
    actor_role: str | None
    action: str
    entity_type: str | None
    entity_id: str | None
    before: dict | None
    after: dict | None
    ip: str | None
    created_at: datetime
