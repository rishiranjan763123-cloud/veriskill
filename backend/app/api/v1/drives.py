import uuid

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import AnyUser, DbSession, OfficerUser, client_ip
from app.core.errors import BadRequest, Forbidden, NotFound
from app.core.permissions import Role
from app.models.company import Company
from app.models.drive import Drive, DriveStatus
from app.schemas.drive import CompanyCreate, CompanyOut, DriveCreate, DriveOut, DriveUpdate
from app.services import audit_service, eligibility_service

router = APIRouter(prefix="/drives", tags=["drives"])


@router.post("/companies", response_model=CompanyOut, status_code=201)
def create_company(body: CompanyCreate, db: DbSession, officer: OfficerUser):
    c = Company(tenant_id=officer.tenant_id, **body.model_dump())
    db.add(c)
    db.commit()
    return c


@router.get("/companies", response_model=list[CompanyOut])
def list_companies(db: DbSession, officer: OfficerUser):
    return list(db.scalars(select(Company).where(Company.tenant_id == officer.tenant_id).order_by(Company.name)))


@router.post("", response_model=DriveOut, status_code=201)
def create_drive(body: DriveCreate, db: DbSession, officer: OfficerUser, request: Request):
    company = db.get(Company, body.company_id)
    if not company or company.tenant_id != officer.tenant_id:
        raise NotFound("Company not found")
    drive = Drive(tenant_id=officer.tenant_id, created_by=officer.id, **body.model_dump())
    db.add(drive)
    db.flush()
    audit_service.log(db, actor=officer, action="drive.create", entity_type="drive", entity_id=drive.id, ip=client_ip(request))
    db.commit()
    return drive


@router.get("", response_model=list[DriveOut])
def list_drives(db: DbSession, user: AnyUser):
    """Officers see every drive; students see only published ones for their college."""
    if user.role not in (Role.OFFICER, Role.STUDENT):
        raise Forbidden("Your role cannot list drives")
    stmt = select(Drive).where(Drive.tenant_id == user.tenant_id).order_by(Drive.created_at.desc())
    if user.role == Role.STUDENT:
        stmt = stmt.where(Drive.status == DriveStatus.PUBLISHED)
    return list(db.scalars(stmt))


def get_drive(db, drive_id: uuid.UUID, tenant_id) -> Drive:
    d = db.get(Drive, drive_id)
    if not d or d.tenant_id != tenant_id:
        raise NotFound("Drive not found")
    return d


@router.get("/{drive_id}", response_model=DriveOut)
def read_drive(drive_id: uuid.UUID, db: DbSession, user: AnyUser):
    d = get_drive(db, drive_id, user.tenant_id)
    if user.role == Role.STUDENT and d.status != DriveStatus.PUBLISHED:
        raise NotFound("Drive not found")
    return d


@router.patch("/{drive_id}", response_model=DriveOut)
def update_drive(drive_id: uuid.UUID, body: DriveUpdate, db: DbSession, officer: OfficerUser):
    d = get_drive(db, drive_id, officer.tenant_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(d, k, v)
    audit_service.log(db, actor=officer, action="drive.update", entity_type="drive", entity_id=d.id, after=body.model_dump(exclude_unset=True, mode="json"))
    db.commit()
    return d


@router.post("/{drive_id}/publish", response_model=DriveOut)
def publish(drive_id: uuid.UUID, db: DbSession, officer: OfficerUser, request: Request):
    d = get_drive(db, drive_id, officer.tenant_id)
    if not eligibility_service.latest_ruleset(db, d.id):
        raise BadRequest("Save eligibility rules before publishing the drive")
    eligibility_service.compute(db, d, officer, client_ip(request))
    d.status = DriveStatus.PUBLISHED
    audit_service.log(db, actor=officer, action="drive.publish", entity_type="drive", entity_id=d.id, ip=client_ip(request))
    db.commit()
    return d


@router.post("/{drive_id}/close", response_model=DriveOut)
def close(drive_id: uuid.UUID, db: DbSession, officer: OfficerUser):
    d = get_drive(db, drive_id, officer.tenant_id)
    d.status = DriveStatus.CLOSED
    audit_service.log(db, actor=officer, action="drive.close", entity_type="drive", entity_id=d.id)
    db.commit()
    return d
