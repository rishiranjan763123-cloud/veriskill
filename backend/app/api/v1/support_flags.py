import uuid

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import DbSession, OfficerUser, StudentUser, client_ip
from app.core.errors import NotFound
from app.models.student import StudentProfile
from app.models.support_flag import SupportFlag
from app.schemas.support_flag import FlagCreate, FlagOut, FlagReview
from app.services import analytics_service, audit_service
from app.utils.dates import utcnow

router = APIRouter(prefix="/support-flags", tags=["support-flags"])


@router.get("", response_model=list[FlagOut])
def queue(db: DbSession, officer: OfficerUser, status: str | None = "pending_review"):
    stmt = select(SupportFlag).where(SupportFlag.tenant_id == officer.tenant_id).order_by(SupportFlag.created_at.desc())
    if status:
        stmt = stmt.where(SupportFlag.status == status)
    return list(db.scalars(stmt))


@router.post("/generate")
def generate(db: DbSession, officer: OfficerUser):
    """Creates rule-based suggestions in the review queue. Nothing is visible to students."""
    n = analytics_service.suggest_support_flags(db, officer.tenant_id)
    db.commit()
    return {"suggestions_created": n}


@router.post("", response_model=FlagOut, status_code=201)
def create(body: FlagCreate, db: DbSession, officer: OfficerUser):
    s = db.get(StudentProfile, body.student_id)
    if not s or s.tenant_id != officer.tenant_id:
        raise NotFound("Student not found")
    flag = SupportFlag(tenant_id=officer.tenant_id, student_id=s.id, source="officer", category=body.category, reason=body.reason,
                       status="confirmed", reviewed_by=officer.id, reviewed_at=utcnow())
    db.add(flag)
    db.commit()
    return flag


@router.post("/{flag_id}/review", response_model=FlagOut)
def review(flag_id: uuid.UUID, body: FlagReview, request: Request, db: DbSession, officer: OfficerUser):
    """Only an officer's confirmation turns a suggestion into a label, and only then can it be shown to the student."""
    flag = db.get(SupportFlag, flag_id)
    if not flag or flag.tenant_id != officer.tenant_id:
        raise NotFound("Flag not found")
    flag.status = "confirmed" if body.confirm else "dismissed"
    flag.reviewed_by, flag.reviewed_at, flag.review_note = officer.id, utcnow(), body.note
    flag.visible_to_student = bool(body.confirm and body.share_with_student)
    audit_service.log(db, actor=officer, action="support_flag.review", entity_type="support_flag", entity_id=flag.id,
                      after={"status": flag.status, "shared": flag.visible_to_student}, ip=client_ip(request))
    db.commit()
    return flag


@router.get("/me")
def mine(db: DbSession, student: StudentUser):
    rows = db.scalars(select(SupportFlag).where(SupportFlag.student_id == student.id, SupportFlag.status == "confirmed",
                                                SupportFlag.visible_to_student.is_(True)))
    return [{"id": f.id, "category": f.category, "message": f.review_note or "Your placement office would like to support you here.",
             "created_at": f.created_at} for f in rows]
