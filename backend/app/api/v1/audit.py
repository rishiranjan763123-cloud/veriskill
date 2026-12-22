import uuid

from fastapi import APIRouter, Depends

from app.api.deps import DbSession, OfficerUser
from app.schemas import Page
from app.schemas.audit import AuditOut
from app.services import audit_service
from app.utils.pagination import PageParams, page_params, paginate

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=Page[AuditOut])
def list_logs(db: DbSession, officer: OfficerUser, params: PageParams = Depends(page_params), action: str | None = None,
              actor_id: uuid.UUID | None = None, entity_type: str | None = None):
    items, total = paginate(db, audit_service.query(db, officer.tenant_id, action=action, actor_id=actor_id, entity_type=entity_type), params)
    return {"items": items, "total": total, "limit": params.limit, "offset": params.offset}
