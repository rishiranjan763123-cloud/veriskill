import uuid

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import DbSession, OfficerUser, StudentUser, client_ip
from app.core.errors import NotFound
from app.models.appeal import Appeal
from app.schemas.appeal import AppealCreate, AppealDecision, AppealOut
from app.services import appeal_service

router = APIRouter(prefix="/appeals", tags=["appeals"])


@router.post("", response_model=AppealOut, status_code=201)
def create(body: AppealCreate, db: DbSession, student: StudentUser):
    appeal = appeal_service.create(db, student, body)
    db.commit()
    return appeal


@router.get("/me", response_model=list[AppealOut])
def mine(db: DbSession, student: StudentUser):
    return list(db.scalars(select(Appeal).where(Appeal.student_id == student.id).order_by(Appeal.created_at.desc())))


@router.get("", response_model=list[AppealOut])
def queue(db: DbSession, officer: OfficerUser, status: str | None = "pending", drive_id: uuid.UUID | None = None):
    stmt = select(Appeal).where(Appeal.tenant_id == officer.tenant_id).order_by(Appeal.created_at)
    if status:
        stmt = stmt.where(Appeal.status == status)
    if drive_id:
        stmt = stmt.where(Appeal.drive_id == drive_id)
    return list(db.scalars(stmt))


@router.post("/{appeal_id}/decide", response_model=AppealOut)
def decide(appeal_id: uuid.UUID, body: AppealDecision, request: Request, db: DbSession, officer: OfficerUser):
    appeal = db.get(Appeal, appeal_id)
    if not appeal or appeal.tenant_id != officer.tenant_id:
        raise NotFound("Appeal not found")
    appeal_service.decide(db, appeal, officer, body.approve, body.note, client_ip(request))
    db.commit()
    return appeal
