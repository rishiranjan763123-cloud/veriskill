
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest, Conflict, NotFound
from app.models.appeal import Appeal, AppealKind
from app.models.drive import Drive
from app.models.student import StudentProfile
from app.models.user import User
from app.services import audit_service, eligibility_service, notification_service
from app.utils.dates import utcnow

CORRECTABLE = {"cgpa": float, "backlogs": int, "branch": str, "batch": int}


def create(db: Session, student: StudentProfile, data) -> Appeal:
    if data.kind == AppealKind.PROFILE_CORRECTION:
        field, value = data.payload.get("field"), data.payload.get("value")
        if field not in CORRECTABLE or value is None:
            raise BadRequest(f"payload needs 'field' in {sorted(CORRECTABLE)} and a 'value'")
        try:
            CORRECTABLE[field](value)
        except (TypeError, ValueError):
            raise BadRequest(f"Invalid value for {field}")
        appeal = Appeal(tenant_id=student.tenant_id, student_id=student.id, kind=data.kind, reason=data.reason,
                        attachments=data.attachments, payload={"field": field, "value": value})
    elif data.kind == AppealKind.ELIGIBILITY:
        if not data.drive_id or not data.failed_rule:
            raise BadRequest("drive_id and failed_rule are required for an eligibility appeal")
        drive = db.get(Drive, data.drive_id)
        if not drive or drive.tenant_id != student.tenant_id:
            raise NotFound("Drive not found")
        result = eligibility_service.student_result(db, drive, student)
        failed_ids = {f["rule_id"] for f in result["failed_rules"]}
        if data.failed_rule not in failed_ids:
            raise BadRequest("That rule is not one of your failed rules", {"failed_rules": sorted(failed_ids)})
        dup = db.scalar(select(Appeal.id).where(Appeal.student_id == student.id, Appeal.drive_id == drive.id,
                                                Appeal.failed_rule == data.failed_rule, Appeal.status == "pending"))
        if dup:
            raise Conflict("You already have a pending appeal for this rule")
        appeal = Appeal(tenant_id=student.tenant_id, student_id=student.id, drive_id=drive.id, kind=data.kind,
                        failed_rule=data.failed_rule, reason=data.reason, attachments=data.attachments)
    else:
        raise BadRequest("Unknown appeal kind")
    db.add(appeal)
    db.flush()
    audit_service.log(db, actor=student.user, action="appeal.create", entity_type="appeal", entity_id=appeal.id, after={"kind": data.kind})
    return appeal


def decide(db: Session, appeal: Appeal, officer: User, approve: bool, note: str, ip: str | None = None) -> Appeal:
    """Human decision. Approving an eligibility appeal waives that rule for this student; the rule version stays on record."""
    if appeal.status != "pending":
        raise BadRequest("This appeal was already decided")
    appeal.status = "approved" if approve else "rejected"
    appeal.decided_by, appeal.decision_note, appeal.decided_at = officer.id, note, utcnow()
    before = None
    if approve and appeal.kind == AppealKind.ELIGIBILITY:
        drive = db.get(Drive, appeal.drive_id)
        student = db.get(StudentProfile, appeal.student_id)
        eligibility_service.student_result(db, drive, student)  # make sure a row exists
        db.flush()
        rs = eligibility_service.latest_ruleset(db, drive.id)
        eligibility_service._evaluate_students(db, drive, rs, [student])
    elif approve and appeal.kind == AppealKind.PROFILE_CORRECTION:
        student = db.get(StudentProfile, appeal.student_id)
        field, value = appeal.payload["field"], CORRECTABLE[appeal.payload["field"]](appeal.payload["value"])
        before = {field: getattr(student, field)}
        setattr(student, field, value)
    audit_service.log(db, actor=officer, action="appeal.decide", entity_type="appeal", entity_id=appeal.id,
                      before=before, after={"status": appeal.status, "note": note}, ip=ip)
    db.flush()
    notification_service.notify_appeal_decision(db, appeal)
    return appeal
