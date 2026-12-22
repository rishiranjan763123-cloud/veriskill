import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest
from app.models.evidence import EvidenceType
from app.models.learning import LearningPlan, LearningStep
from app.models.mock_drive import MockReport
from app.models.role_requirement import JobRole
from app.models.student import StudentProfile
from app.services import evidence_service, readiness_service, skill_state_service

PRACTICE_EVIDENCE_MIN = 70.0


def generate(db: Session, student: StudentProfile, role: JobRole, source_report_id: uuid.UUID | None = None) -> LearningPlan:
    cov = readiness_service.role_coverage(db, student, role)
    for old in db.scalars(select(LearningPlan).where(LearningPlan.student_id == student.id, LearningPlan.status == "active")):
        old.status = "archived"
    gaps = sorted((i for i in cov["items"] if i["label"] == "build"), key=lambda i: (-i["importance"], i["coverage"]))
    plan = LearningPlan(tenant_id=student.tenant_id, student_id=student.id, role_id=role.id, source_report_id=source_report_id,
                        details={"baseline_coverage": cov["coverage_pct"] / 100, "current_coverage": cov["coverage_pct"] / 100,
                                 "gaps": [g["skill"] for g in gaps]})
    db.add(plan)
    db.flush()
    specs: list[tuple[str, str, uuid.UUID | None, dict]] = []
    for g in gaps[:3]:
        specs.append((f"{g['skill']} practice", "practice", g["skill_id"], {"why": g["note"]}))
    if gaps:
        names = ", ".join(g["skill"] for g in gaps[:2])
        specs.append((f"Build a small {role.name} project using {names}", "project", gaps[0]["skill_id"],
                      {"why": "A project creates code and test evidence you can show."}))
    specs.append(("Retake the role mock drive", "reassess", None, {"why": "Compare new results with your previous report."}))
    for n, (title, kind, skill_id, details) in enumerate(specs, start=1):
        db.add(LearningStep(tenant_id=student.tenant_id, plan_id=plan.id, order_no=n, title=title, kind=kind, skill_id=skill_id,
                            status="next" if n == 1 else "todo", details=details))
    db.flush()
    db.refresh(plan, attribute_names=["steps"])
    return plan


def active_plan(db: Session, student_id: uuid.UUID) -> LearningPlan | None:
    return db.scalar(select(LearningPlan).where(LearningPlan.student_id == student_id, LearningPlan.status == "active")
                     .order_by(LearningPlan.created_at.desc()))


def complete_step(db: Session, student: StudentProfile, step: LearningStep, *, score_pct: float | None, artifact_ref: str | None, notes: str | None) -> LearningStep:
    if step.status not in ("next", "in_progress"):
        raise BadRequest("Finish the earlier steps first" if step.status == "todo" else "This step is already complete")
    plan = db.get(LearningPlan, step.plan_id)
    details = dict(step.details or {})
    if notes:
        details["notes"] = notes
    if step.kind == "practice":
        details["score_pct"] = score_pct
        if score_pct is not None and score_pct >= PRACTICE_EVIDENCE_MIN and step.skill_id:
            ss = skill_state_service.ensure_student_skill(db, tenant_id=student.tenant_id, student_id=student.id, skill_id=step.skill_id)
            ev = evidence_service.add_evidence(db, student_skill=ss, type=EvidenceType.LAB, source="Practice set", title=step.title,
                                               score=score_pct, max_score=100, actor=student.user)  # pending: an officer or mentor confirms it
            step.evidence_id = ev.id
    elif step.kind == "project":
        if not artifact_ref:
            raise BadRequest("Add a link to your project (artifact_ref) to complete this step")
        ss = skill_state_service.ensure_student_skill(db, tenant_id=student.tenant_id, student_id=student.id, skill_id=step.skill_id)
        ev = evidence_service.add_evidence(db, student_skill=ss, type=EvidenceType.PROJECT, source="Learning path project",
                                           title=step.title, artifact_ref=artifact_ref, actor=student.user)
        step.evidence_id = ev.id
    elif step.kind == "reassess":
        newer = db.scalar(select(MockReport.id).where(MockReport.student_id == student.id, MockReport.status == "completed",
                                                      MockReport.completed_at > plan.created_at))
        if not newer:
            raise BadRequest("Complete a new mock drive run before closing this step")
    step.details, step.status = details, "complete"
    steps = sorted(plan.steps, key=lambda s: s.order_no)
    nxt = next((s for s in steps if s.status == "todo"), None)
    if nxt:
        nxt.status = "next"
    else:
        plan.status = "completed"
    role = db.get(JobRole, plan.role_id)
    cov = readiness_service.role_coverage(db, student, role)
    plan.details = {**plan.details, "current_coverage": cov["coverage_pct"] / 100}
    return step


def progress(plan: LearningPlan) -> dict:
    base, cur = plan.details.get("baseline_coverage", 0), plan.details.get("current_coverage", 0)
    done = sum(1 for s in plan.steps if s.status == "complete")
    return {"steps_done": done, "steps_total": len(plan.steps), "coverage_change_pts": round((cur - base) * 100, 1)}
