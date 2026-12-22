import uuid

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import DbSession, OfficerUser, StudentUser, client_ip
from app.core.errors import BadRequest, Conflict, NotFound
from app.models.application import Application, Stage
from app.models.drive import Drive, DriveStatus
from app.schemas.application import ApplicationCreate, ApplicationOut, ApplicationUpdate
from app.services import audit_service, eligibility_service, notification_service
from app.utils.dates import as_utc, utcnow

router = APIRouter(prefix="/applications", tags=["applications"])
VALID_STAGES = set(Stage.ORDER) | {Stage.REJECTED}


@router.post("", response_model=ApplicationOut, status_code=201)
def apply(body: ApplicationCreate, db: DbSession, student: StudentUser):
    drive = db.get(Drive, body.drive_id)
    if not drive or drive.tenant_id != student.tenant_id or drive.status != DriveStatus.PUBLISHED:
        raise NotFound("Drive not found")
    if drive.application_deadline and as_utc(drive.application_deadline) < utcnow():
        raise BadRequest("The application deadline has passed")
    if not eligibility_service.is_eligible(db, drive, student):
        raise BadRequest("You are not eligible for this drive. See the failed rule and consider an appeal.")
    if db.scalar(select(Application.id).where(Application.drive_id == drive.id, Application.student_id == student.id)):
        raise Conflict("You have already applied")
    app_ = Application(tenant_id=student.tenant_id, drive_id=drive.id, student_id=student.id)
    db.add(app_)
    db.commit()
    return app_


@router.get("/me", response_model=list[ApplicationOut])
def mine(db: DbSession, student: StudentUser):
    return list(db.scalars(select(Application).where(Application.student_id == student.id).order_by(Application.created_at.desc())))


@router.get("", response_model=list[ApplicationOut])
def for_drive(db: DbSession, officer: OfficerUser, drive_id: uuid.UUID, stage: str | None = None):
    stmt = select(Application).where(Application.tenant_id == officer.tenant_id, Application.drive_id == drive_id)
    if stage:
        stmt = stmt.where(Application.stage == stage)
    return list(db.scalars(stmt))


@router.patch("/{application_id}", response_model=ApplicationOut)
def set_stage(application_id: uuid.UUID, body: ApplicationUpdate, request: Request, db: DbSession, officer: OfficerUser):
    """Stage changes are manual, by an officer, and audited. No AI output can move a student between stages."""
    app_ = db.get(Application, application_id)
    if not app_ or app_.tenant_id != officer.tenant_id:
        raise NotFound("Application not found")
    if body.stage not in VALID_STAGES:
        raise BadRequest("Invalid stage", {"allowed": sorted(VALID_STAGES)})
    before = {"stage": app_.stage}
    app_.stage, app_.updated_by = body.stage, officer.id
    if body.offer_ctc_lpa is not None:
        app_.offer_ctc_lpa = body.offer_ctc_lpa
    if body.notes is not None:
        app_.notes = body.notes
    audit_service.log(db, actor=officer, action="application.stage", entity_type="application", entity_id=app_.id,
                      before=before, after={"stage": app_.stage}, ip=client_ip(request))
    db.commit()
    notification_service.notify_status_change(db, app_)
    return app_
