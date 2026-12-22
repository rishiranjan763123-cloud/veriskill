import uuid

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import DbSession, OfficerUser, StudentUser, client_ip
from app.api.v1.drives import get_drive
from app.models.eligibility import EligibilityResult, EligibilityRuleSet
from app.models.student import StudentProfile
from app.schemas.eligibility import EligibilityOut, RuleSetCreate, RuleSetOut
from app.services import eligibility_service

router = APIRouter(prefix="/drives", tags=["eligibility"])


@router.post("/{drive_id}/rules", response_model=RuleSetOut, status_code=201)
def save_rules(drive_id: uuid.UUID, body: RuleSetCreate, request: Request, db: DbSession, officer: OfficerUser):
    drive = get_drive(db, drive_id, officer.tenant_id)
    rs = eligibility_service.create_rule_set(db, drive, body.rules, officer, client_ip(request))
    db.commit()
    return rs


@router.get("/{drive_id}/rules", response_model=list[RuleSetOut])
def rule_versions(drive_id: uuid.UUID, db: DbSession, officer: OfficerUser):
    get_drive(db, drive_id, officer.tenant_id)
    return list(db.scalars(select(EligibilityRuleSet).where(EligibilityRuleSet.drive_id == drive_id).order_by(EligibilityRuleSet.version.desc())))


@router.post("/{drive_id}/eligibility/compute")
def compute(drive_id: uuid.UUID, request: Request, db: DbSession, officer: OfficerUser):
    drive = get_drive(db, drive_id, officer.tenant_id)
    summary = eligibility_service.compute(db, drive, officer, client_ip(request))
    db.commit()
    return summary


@router.get("/{drive_id}/eligibility")
def officer_list(drive_id: uuid.UUID, db: DbSession, officer: OfficerUser, eligible: bool | None = None, limit: int = 200, offset: int = 0):
    get_drive(db, drive_id, officer.tenant_id)
    rows = db.execute(select(EligibilityResult, StudentProfile).join(StudentProfile, StudentProfile.id == EligibilityResult.student_id)
                      .where(EligibilityResult.drive_id == drive_id).order_by(StudentProfile.roll_no)).all()
    items = [{"student_id": s.id, "roll_no": s.roll_no, "name": s.user.full_name, "branch": s.branch, "eligible": r.is_eligible,
              "rule_version": r.rule_version, "failed_rules": r.failed_rules, "overridden": r.overridden} for r, s in rows
             if eligible is None or r.is_eligible == eligible]
    return {"total": len(items), "eligible_count": sum(1 for i in items if i["eligible"]), "items": items[offset:offset + limit]}


@router.get("/{drive_id}/eligibility/me", response_model=EligibilityOut)
def my_eligibility(drive_id: uuid.UUID, db: DbSession, student: StudentUser):
    drive = get_drive(db, drive_id, student.tenant_id)
    result = eligibility_service.student_result(db, drive, student)
    db.commit()
    return result
