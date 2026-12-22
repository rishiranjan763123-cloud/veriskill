from fastapi import APIRouter, Request

from app.api.deps import DbSession, OfficerUser, client_ip
from app.schemas.fairness import FairnessOut, FairnessRun
from app.services import audit_service, fairness_service

router = APIRouter(prefix="/fairness", tags=["fairness"])


@router.post("/run", response_model=list[FairnessOut])
def run(body: FairnessRun, request: Request, db: DbSession, officer: OfficerUser):
    rows = fairness_service.run(db, officer.tenant_id, body.drive_id)
    audit_service.log(db, actor=officer, action="fairness.run", entity_type="drive", entity_id=body.drive_id, ip=client_ip(request))
    db.commit()
    return rows


@router.get("")
def latest(db: DbSession, officer: OfficerUser, drive_id: str | None = None):
    import uuid

    rows = fairness_service.latest(db, officer.tenant_id, uuid.UUID(drive_id) if drive_id else None)
    return {"limitations": fairness_service.LIMITATIONS, "items": [FairnessOut.model_validate(r) for r in rows]}
