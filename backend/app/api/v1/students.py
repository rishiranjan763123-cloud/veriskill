import uuid

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile
from sqlalchemy import or_, select

from app.api.deps import DbSession, OfficerUser, StudentUser, client_ip
from app.core.config import get_settings
from app.core.errors import Conflict, NotFound
from app.models.student import StudentProfile
from app.models.user import User
from app.schemas import Page
from app.schemas.consent import ConsentOut, ConsentUpdate
from app.schemas.student import (
    ImportResult,
    StudentCreate,
    StudentOfficerUpdate,
    StudentOut,
    StudentSelfUpdate,
)
from app.services import audit_service, consent_service, resume_service, student_import_service
from app.utils.csv_utils import decode_upload, read_csv_text
from app.utils.pagination import PageParams, page_params, paginate

router = APIRouter(prefix="/students", tags=["students"])


def _out(s: StudentProfile) -> dict:
    d = StudentOut.model_validate(s).model_dump()
    d["full_name"], d["email"] = s.user.full_name, s.user.email
    return d


# ---- student self-service (declared before /{student_id} so "me" is not parsed as an id) ----
@router.get("/me", response_model=StudentOut)
def my_profile(student: StudentUser):
    return _out(student)


@router.patch("/me", response_model=StudentOut)
def update_my_profile(body: StudentSelfUpdate, student: StudentUser, db: DbSession):
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(student, k, v)
    db.commit()
    return _out(student)


@router.get("/me/consents", response_model=list[dict])
def my_consents(student: StudentUser, db: DbSession):
    return consent_service.current_consents(db, student.id)


@router.put("/me/consents/{scope}", response_model=ConsentOut)
def set_my_consent(scope: str, body: ConsentUpdate, student: StudentUser, db: DbSession, request: Request):
    row = consent_service.set_consent(db, tenant_id=student.tenant_id, student_id=student.id, scope=scope, granted=body.granted)
    audit_service.log(db, actor=student.user, action="consent.set", entity_type="consent", entity_id=student.id,
                      after={"scope": scope, "granted": body.granted}, ip=client_ip(request))
    db.commit()
    return row


@router.get("/consents/matrix")
def visibility_matrix(student: StudentUser):
    return consent_service.visibility_matrix()


@router.get("/me/resume")
def my_resume(student: StudentUser, db: DbSession, format: str = Query("pdf", pattern="^(pdf|html)$")):
    data, content_type, filename = resume_service.render(db, student, format)
    return Response(content=data, media_type=content_type, headers={"Content-Disposition": f'inline; filename="{filename}"'})


# ---- officer ----
@router.get("", response_model=Page[StudentOut])
def list_students(officer: OfficerUser, db: DbSession, params: PageParams = Depends(page_params), q: str | None = None,
                  branch: str | None = None, batch: int | None = None):
    stmt = select(StudentProfile).join(User, User.id == StudentProfile.user_id).where(StudentProfile.tenant_id == officer.tenant_id)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(User.full_name.ilike(like), StudentProfile.roll_no.ilike(like), User.email.ilike(like)))
    if branch:
        stmt = stmt.where(StudentProfile.branch == branch)
    if batch:
        stmt = stmt.where(StudentProfile.batch == batch)
    items, total = paginate(db, stmt.order_by(StudentProfile.roll_no), params)
    return {"items": [_out(s) for s in items], "total": total, "limit": params.limit, "offset": params.offset}


@router.post("", response_model=StudentOut, status_code=201)
def create_student(body: StudentCreate, officer: OfficerUser, db: DbSession, request: Request):
    if db.scalar(select(User.id).where(User.email == body.email.lower())):
        raise Conflict("Email already registered")
    data = body.model_dump()
    data["email"] = body.email.lower()
    profile = student_import_service.create_student(db, officer.tenant_id, data)
    audit_service.log(db, actor=officer, action="student.create", entity_type="student", entity_id=profile.id, ip=client_ip(request))
    db.commit()
    return _out(profile)


@router.post("/import", response_model=ImportResult)
async def import_students(officer: OfficerUser, db: DbSession, request: Request, file: UploadFile = File(...)):
    text = decode_upload(await file.read())
    rows = read_csv_text(text)
    if len(rows) > get_settings().import_async_threshold:
        from app.workers.tasks.import_students import import_students as task

        job = task.delay(str(officer.tenant_id), str(officer.id), text)
        return {"created": 0, "updated": 0, "errors": [], "job_id": job.id}
    return student_import_service.import_roster(db, officer.tenant_id, rows, officer, client_ip(request))


@router.get("/import/{job_id}")
def import_status(job_id: str, officer: OfficerUser):
    from celery.result import AsyncResult

    res = AsyncResult(job_id)
    return {"job_id": job_id, "state": res.state, "result": res.result if res.ready() and res.successful() else None}


def _get(db, officer: User, student_id: uuid.UUID) -> StudentProfile:
    s = db.get(StudentProfile, student_id)
    if not s or s.tenant_id != officer.tenant_id:
        raise NotFound("Student not found")
    return s


@router.get("/{student_id}", response_model=StudentOut)
def get_student(student_id: uuid.UUID, officer: OfficerUser, db: DbSession):
    return _out(_get(db, officer, student_id))


@router.patch("/{student_id}", response_model=StudentOut)
def update_student(student_id: uuid.UUID, body: StudentOfficerUpdate, officer: OfficerUser, db: DbSession, request: Request):
    s = _get(db, officer, student_id)
    changes = body.model_dump(exclude_unset=True)
    before = {k: getattr(s, k) for k in changes}
    for k, v in changes.items():
        setattr(s, k, v)
    audit_service.log(db, actor=officer, action="student.update", entity_type="student", entity_id=s.id, before=before, after=changes, ip=client_ip(request))
    db.commit()
    return _out(s)
