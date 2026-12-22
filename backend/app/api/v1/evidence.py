import uuid

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import select

from app.api.deps import DbSession, OfficerUser, StudentUser, client_ip
from app.core.errors import BadRequest, NotFound
from app.integrations.storage import get_storage
from app.models.evidence import Evidence, EvidenceStatus
from app.models.skill import StudentSkill
from app.schemas.evidence import EvidenceCreate, EvidenceOut, EvidenceReview
from app.services import evidence_service

router = APIRouter(prefix="/evidence", tags=["evidence"])
ALLOWED_UPLOADS = {"application/pdf": "pdf", "image/png": "png", "image/jpeg": "jpg"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@router.post("", response_model=EvidenceOut, status_code=201)
def add_my_evidence(body: EvidenceCreate, db: DbSession, student: StudentUser):
    """Student-supplied proof always starts as 'pending' until an officer or mentor accepts it."""
    ss = db.get(StudentSkill, body.student_skill_id)
    if not ss or ss.student_id != student.id:
        raise NotFound("Skill record not found")
    ev = evidence_service.add_evidence(db, student_skill=ss, actor=student.user, **body.model_dump(exclude={"student_skill_id"}))
    db.commit()
    return ev


@router.post("/upload")
async def upload_artifact(student: StudentUser, file: UploadFile = File(...)):
    ext = ALLOWED_UPLOADS.get(file.content_type or "")
    if not ext:
        raise BadRequest("Only PDF, PNG or JPEG files are accepted")
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise BadRequest("File is larger than 5 MB")
    key = f"{student.tenant_id}/{student.id}/{uuid.uuid4().hex}.{ext}"
    get_storage().put_bytes(key, data, file.content_type)
    return {"artifact_ref": key}


@router.get("/pending", response_model=list[EvidenceOut])
def pending(db: DbSession, officer: OfficerUser):
    return list(db.scalars(select(Evidence).where(Evidence.tenant_id == officer.tenant_id, Evidence.status == EvidenceStatus.PENDING)
                           .order_by(Evidence.created_at)))


@router.post("/{evidence_id}/review", response_model=EvidenceOut)
def review(evidence_id: uuid.UUID, body: EvidenceReview, request: Request, db: DbSession, officer: OfficerUser):
    ev = db.get(Evidence, evidence_id)
    if not ev or ev.tenant_id != officer.tenant_id:
        raise NotFound("Evidence not found")
    evidence_service.review_evidence(db, ev, accept=body.accept, officer=officer, note=body.note, ip=client_ip(request))
    db.commit()
    return ev


@router.delete("/{evidence_id}", status_code=204)
def withdraw(evidence_id: uuid.UUID, db: DbSession, student: StudentUser):
    ev = db.get(Evidence, evidence_id)
    if not ev or ev.student_id != student.id:
        raise NotFound("Evidence not found")
    evidence_service.delete_pending(db, ev, student.user)
    db.commit()
    return Response(status_code=204)


@router.get("/{evidence_id}/download")
def download(evidence_id: uuid.UUID, db: DbSession, student: StudentUser):
    ev = db.get(Evidence, evidence_id)
    if not ev or ev.student_id != student.id or not ev.artifact_ref or "://" in ev.artifact_ref:
        raise NotFound("No stored file for this evidence")
    storage = get_storage()
    url = storage.presigned_url(ev.artifact_ref)
    if url:
        return {"url": url}
    return Response(content=storage.get_bytes(ev.artifact_ref), media_type="application/octet-stream")
