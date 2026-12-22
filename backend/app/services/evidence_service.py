from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import BadRequest
from app.models.evidence import Evidence, EvidenceStatus, EvidenceType
from app.models.skill import StudentSkill
from app.models.user import User
from app.services import audit_service, skill_state_service
from app.utils.dates import add_days, utcnow

# Evidence produced by the platform itself is accepted automatically; anything a student supplies waits for review.
AUTO_ACCEPT = {EvidenceType.ASSESSMENT, EvidenceType.GITHUB}


def add_evidence(
    db: Session,
    *,
    student_skill: StudentSkill,
    type: str,
    source: str,
    title: str,
    score: float | None = None,
    max_score: float | None = None,
    artifact_ref: str | None = None,
    details: dict | None = None,
    verified_at: datetime | None = None,
    expires_at: datetime | None = None,
    status: str | None = None,
    actor: User | None = None,
) -> Evidence:
    status = status or (EvidenceStatus.ACCEPTED if type in AUTO_ACCEPT else EvidenceStatus.PENDING)
    verified = verified_at or utcnow()
    ev = Evidence(
        tenant_id=student_skill.tenant_id, student_id=student_skill.student_id, student_skill_id=student_skill.id,
        type=type, source=source, title=title, score=score, max_score=max_score, artifact_ref=artifact_ref,
        details=details or {}, status=status,
        verified_at=verified if status == EvidenceStatus.ACCEPTED else None,
        expires_at=(expires_at or add_days(verified, student_skill.skill.validity_days)) if status == EvidenceStatus.ACCEPTED else None,
    )
    db.add(ev)
    student_skill.evidence.append(ev)
    skill_state_service.recompute(db, student_skill)
    audit_service.log(db, actor=actor, action="evidence.add", entity_type="evidence", entity_id=ev.id,
                      after={"type": type, "status": status, "skill_id": str(student_skill.skill_id)},
                      tenant_id=student_skill.tenant_id)
    db.flush()
    return ev


def review_evidence(db: Session, ev: Evidence, *, accept: bool, officer: User, note: str | None, ip: str | None = None) -> Evidence:
    if ev.status != EvidenceStatus.PENDING:
        raise BadRequest("Only pending evidence can be reviewed")
    ss = ev.student_skill
    if accept:
        ev.status = EvidenceStatus.ACCEPTED
        ev.verified_at = utcnow()
        ev.expires_at = add_days(ev.verified_at, ss.skill.validity_days)
    else:
        ev.status = EvidenceStatus.REJECTED
    ev.reviewed_by, ev.review_note = officer.id, note
    skill_state_service.recompute(db, ss)
    audit_service.log(db, actor=officer, action="evidence.review", entity_type="evidence", entity_id=ev.id,
                      after={"accepted": accept, "note": note}, ip=ip)
    return ev


def delete_pending(db: Session, ev: Evidence, actor: User) -> None:
    if ev.status != EvidenceStatus.PENDING:
        raise BadRequest("Only pending evidence can be withdrawn")
    ss = ev.student_skill
    ss.evidence.remove(ev)
    db.delete(ev)
    skill_state_service.recompute(db, ss)
    audit_service.log(db, actor=actor, action="evidence.withdraw", entity_type="evidence", entity_id=ev.id)
