import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest
from app.models.appeal import Appeal, AppealKind
from app.models.drive import Drive
from app.models.eligibility import EligibilityResult, EligibilityRuleSet
from app.models.skill import Skill, StudentSkill
from app.models.student import StudentProfile
from app.models.user import User
from app.rules.eligibility_rules import StudentContext, evaluate
from app.rules.validators import validate_rules
from app.services import audit_service
from app.utils.dates import utcnow


def latest_ruleset(db: Session, drive_id: uuid.UUID) -> EligibilityRuleSet | None:
    return db.scalar(select(EligibilityRuleSet).where(EligibilityRuleSet.drive_id == drive_id).order_by(EligibilityRuleSet.version.desc()))


def create_rule_set(db: Session, drive: Drive, rules: list[dict], officer: User, ip: str | None = None) -> EligibilityRuleSet:
    """Rule sets are immutable and numbered; editing creates the next version."""
    normalised = validate_rules(rules)
    version = (db.scalar(select(func.max(EligibilityRuleSet.version)).where(EligibilityRuleSet.drive_id == drive.id)) or 0) + 1
    rs = EligibilityRuleSet(tenant_id=drive.tenant_id, drive_id=drive.id, version=version, rules=normalised, created_by=officer.id)
    db.add(rs)
    db.flush()
    audit_service.log(db, actor=officer, action="eligibility.rules_saved", entity_type="drive", entity_id=drive.id,
                      after={"version": version, "rules": normalised}, ip=ip)
    return rs


def _contexts(db: Session, students: list[StudentProfile]) -> dict[uuid.UUID, StudentContext]:
    ids = [s.id for s in students]
    states: dict[uuid.UUID, dict[str, str]] = {}
    if ids:
        for sid, name, state in db.execute(select(StudentSkill.student_id, Skill.name, StudentSkill.state)
                                           .join(Skill, Skill.id == StudentSkill.skill_id).where(StudentSkill.student_id.in_(ids))):
            states.setdefault(sid, {})[name.lower()] = state
    out = {}
    for s in students:
        st = states.get(s.id, {})
        out[s.id] = StudentContext(cgpa=s.cgpa, backlogs=s.backlogs, branch=s.branch, batch=s.batch,
                                   verified_skills={k for k, v in st.items() if v == "verified"}, skill_states=st)
    return out


def _evaluate_students(db: Session, drive: Drive, rs: EligibilityRuleSet, students: list[StudentProfile]) -> dict:
    waived: dict[uuid.UUID, set[str]] = {}
    for a in db.scalars(select(Appeal).where(Appeal.drive_id == drive.id, Appeal.kind == AppealKind.ELIGIBILITY, Appeal.status == "approved")):
        waived.setdefault(a.student_id, set()).add(a.failed_rule)
    existing = {r.student_id: r for r in db.scalars(select(EligibilityResult).where(EligibilityResult.drive_id == drive.id))}
    contexts = _contexts(db, students)
    eligible = ineligible = 0
    for s in students:
        failed = evaluate(rs.rules, contexts[s.id])
        w = waived.get(s.id, set())
        failed = [{**f, "waived": f["rule_id"] in w} for f in failed]
        overridden = bool(failed) and all(f["waived"] for f in failed)
        row = existing.get(s.id)
        if not row:
            row = EligibilityResult(tenant_id=drive.tenant_id, drive_id=drive.id, student_id=s.id, rule_version=rs.version, passed=not failed)
            db.add(row)
        row.rule_version, row.passed, row.failed_rules, row.overridden, row.computed_at = rs.version, not failed, failed, overridden, utcnow()
        if row.is_eligible:
            eligible += 1
        else:
            ineligible += 1
    db.flush()
    return {"eligible": eligible, "ineligible": ineligible}


def compute(db: Session, drive: Drive, officer: User | None = None, ip: str | None = None) -> dict:
    rs = latest_ruleset(db, drive.id)
    if not rs:
        raise BadRequest("Define eligibility rules before computing eligibility")
    students = list(db.scalars(select(StudentProfile).where(StudentProfile.tenant_id == drive.tenant_id, StudentProfile.placement_opted_in.is_(True))))
    summary = _evaluate_students(db, drive, rs, students)
    summary.update({"rule_version": rs.version, "evaluated": len(students)})
    audit_service.log(db, actor=officer, action="eligibility.computed", entity_type="drive", entity_id=drive.id, after=summary, ip=ip,
                      tenant_id=drive.tenant_id)
    return summary


def serialize(drive_id: uuid.UUID, student_id: uuid.UUID, row: EligibilityResult | None, version: int | None) -> dict:
    if row is None:
        return {"drive_id": drive_id, "student_id": student_id, "rule_version": version, "eligible": True,
                "passed_rules": True, "overridden": False, "failed_rules": []}
    return {"drive_id": drive_id, "student_id": student_id, "rule_version": row.rule_version, "eligible": row.is_eligible,
            "passed_rules": row.passed, "overridden": row.overridden, "failed_rules": row.failed_rules}


def student_result(db: Session, drive: Drive, student: StudentProfile) -> dict:
    """The student sees the exact failed rule(s). Recomputed on demand if rules changed since the last run."""
    rs = latest_ruleset(db, drive.id)
    if not rs:
        return serialize(drive.id, student.id, None, None)
    row = db.scalar(select(EligibilityResult).where(EligibilityResult.drive_id == drive.id, EligibilityResult.student_id == student.id))
    if row is None or row.rule_version != rs.version:
        _evaluate_students(db, drive, rs, [student])
        row = db.scalar(select(EligibilityResult).where(EligibilityResult.drive_id == drive.id, EligibilityResult.student_id == student.id))
    return serialize(drive.id, student.id, row, rs.version)


def is_eligible(db: Session, drive: Drive, student: StudentProfile) -> bool:
    return student_result(db, drive, student)["eligible"]
