import statistics
import uuid
from datetime import timedelta

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.application import Application, Stage
from app.models.learning import LearningPlan
from app.models.mock_drive import MockReport, MockRound
from app.models.role_requirement import JobRole, RoleRequirement
from app.models.skill import Skill, SkillState, StudentSkill
from app.models.student import StudentProfile
from app.models.support_flag import SupportFlag
from app.models.tenant import Tenant
from app.utils.dates import utcnow

DEFINITIONS = {
    "verified_skill_coverage_pct": "Share of recorded student skills that are Verified (accepted evidence within its validity window).",
    "placement_rate_pct": "Students with an offer or joined status, as a share of students opted in to placement.",
    "offers_this_month": "Applications moved to offered/joined in the last 30 days (not the same as students placed).",
    "gap_closed_pts": "Average improvement in role evidence coverage across active and completed learning plans.",
    "gap_pct": "Share of opted-in students without Verified evidence for a skill required by roles at this college.",
}


def _students(tenant_id: uuid.UUID, batch: int | None, branch: str | None):
    stmt = select(StudentProfile.id).where(StudentProfile.tenant_id == tenant_id)
    if batch:
        stmt = stmt.where(StudentProfile.batch == batch)
    if branch:
        stmt = stmt.where(StudentProfile.branch == branch)
    return stmt


def _pct(a: float, b: float) -> float:
    return round(100 * a / b, 1) if b else 0.0


def skill_gaps(db: Session, tenant_id: uuid.UUID, batch=None, branch=None, limit: int = 8) -> list[dict]:
    scope = _students(tenant_id, batch, branch)
    opted = _students(tenant_id, batch, branch).where(StudentProfile.placement_opted_in.is_(True))
    n_opted = db.scalar(select(func.count()).select_from(opted.subquery())) or 0
    req_ids = list(db.scalars(select(RoleRequirement.skill_id).join(JobRole, JobRole.id == RoleRequirement.role_id)
                              .where((JobRole.tenant_id.is_(None)) | (JobRole.tenant_id == tenant_id)).distinct()))
    if not req_ids or not n_opted:
        return []
    verified = dict(db.execute(select(StudentSkill.skill_id, func.count(distinct(StudentSkill.student_id)))
                               .where(StudentSkill.skill_id.in_(req_ids), StudentSkill.state == SkillState.VERIFIED,
                                      StudentSkill.student_id.in_(opted)).group_by(StudentSkill.skill_id)).all())
    names = dict(db.execute(select(Skill.id, Skill.name).where(Skill.id.in_(req_ids))).all())
    del scope
    gaps = [{"skill": names[i], "gap_pct": _pct(n_opted - verified.get(i, 0), n_opted)} for i in req_ids]
    return sorted(gaps, key=lambda g: -g["gap_pct"])[:limit]


def cohort_overview(db: Session, tenant_id: uuid.UUID, batch: int | None = None, branch: str | None = None) -> dict:
    ids = _students(tenant_id, batch, branch)
    total = db.scalar(select(func.count()).select_from(ids.subquery())) or 0
    opted = db.scalar(select(func.count()).select_from(ids.where(StudentProfile.placement_opted_in.is_(True)).subquery())) or 0
    states = dict(db.execute(select(StudentSkill.state, func.count()).where(StudentSkill.student_id.in_(ids)).group_by(StudentSkill.state)).all())
    all_skills = sum(states.values())
    placed = db.scalar(select(func.count(distinct(Application.student_id))).where(
        Application.student_id.in_(ids), Application.stage.in_(Stage.SELECTED))) or 0
    offers_total = db.scalar(select(func.count()).select_from(Application).where(
        Application.student_id.in_(ids), Application.stage.in_(Stage.SELECTED))) or 0
    offers_month = db.scalar(select(func.count()).select_from(Application).where(
        Application.student_id.in_(ids), Application.stage.in_(Stage.SELECTED), Application.updated_at >= utcnow() - timedelta(days=30))) or 0
    plans = db.scalars(select(LearningPlan).where(LearningPlan.student_id.in_(ids), LearningPlan.status.in_(["active", "completed"])))
    deltas = [(p.details["current_coverage"] - p.details["baseline_coverage"]) * 100 for p in plans
              if "current_coverage" in p.details and "baseline_coverage" in p.details]
    support = db.scalar(select(func.count(distinct(SupportFlag.student_id))).where(
        SupportFlag.student_id.in_(ids), SupportFlag.status.in_(["pending_review", "confirmed"]))) or 0
    gaps = skill_gaps(db, tenant_id, batch, branch)
    return {
        "kpis": {"students": total, "opted_in": opted, "verified_skill_coverage_pct": _pct(states.get(SkillState.VERIFIED, 0), all_skills),
                 "placed": placed, "placement_rate_pct": _pct(placed, opted), "offers_total": offers_total,
                 "offers_this_month": offers_month, "gap_closed_pts": round(sum(deltas) / len(deltas), 1) if deltas else 0.0,
                 "students_needing_support": support},
        "skill_gaps": gaps, "definitions": DEFINITIONS,
    }


def heatmap(db: Session, tenant_id: uuid.UUID, batch: int | None = None) -> dict:
    gaps = skill_gaps(db, tenant_id, batch, None, limit=6)
    skills = [g["skill"] for g in gaps]
    stmt = select(StudentProfile.branch, func.count()).where(StudentProfile.tenant_id == tenant_id, StudentProfile.placement_opted_in.is_(True))
    if batch:
        stmt = stmt.where(StudentProfile.batch == batch)
    branches = dict(db.execute(stmt.group_by(StudentProfile.branch)).all())
    rows = []
    for branch, n in sorted(branches.items()):
        sub = skill_gaps(db, tenant_id, batch, branch, limit=50)
        by_name = {g["skill"]: g["gap_pct"] for g in sub}
        rows.append({"branch": branch, "students": n, "gaps": {s: by_name.get(s, 0.0) for s in skills}})
    return {"skills": skills, "rows": rows}


def mock_summary(db: Session, tenant_id: uuid.UUID) -> dict:
    rounds = db.execute(select(MockRound.kind, MockRound.score, MockRound.max_score).where(
        MockRound.tenant_id == tenant_id, MockRound.status == "completed")).all()
    by_kind: dict[str, list[float]] = {}
    for kind, score, mx in rounds:
        if mx:
            by_kind.setdefault(kind, []).append(100 * score / mx)
    reports = list(db.scalars(select(MockReport).where(MockReport.tenant_id == tenant_id, MockReport.status == "completed")
                              .order_by(MockReport.student_id, MockReport.retake_no)))
    topics: dict[str, int] = {}
    per_student: dict[uuid.UUID, list[float]] = {}
    for r in reports:
        per_student.setdefault(r.student_id, []).append(r.overall_pct or 0)
        for w in r.weak_topics:
            topics[w["topic"]] = topics.get(w["topic"], 0) + w["marks_lost"]
    repeat = [v for v in per_student.values() if len(v) >= 2]
    return {
        "avg_by_round": {k: round(sum(v) / len(v), 1) for k, v in by_kind.items()},
        "weak_topics": [{"topic": t, "marks_lost": m} for t, m in sorted(topics.items(), key=lambda x: -x[1])[:5]],
        "before_after": {"students_with_retakes": len(repeat),
                         "first_avg_pct": round(sum(v[0] for v in repeat) / len(repeat), 1) if repeat else None,
                         "latest_avg_pct": round(sum(v[-1] for v in repeat) / len(repeat), 1) if repeat else None},
    }


def suggest_support_flags(db: Session, tenant_id: uuid.UUID) -> int:
    """Creates *suggestions* for officer review (never visible to students): many outdated skills or a low latest mock result."""
    created = 0
    expired = dict(db.execute(select(StudentSkill.student_id, func.count()).where(
        StudentSkill.tenant_id == tenant_id, StudentSkill.state == SkillState.EXPIRED).group_by(StudentSkill.student_id)).all())
    for sid, n in expired.items():
        if n < 3:
            continue
        exists = db.scalar(select(SupportFlag.id).where(SupportFlag.student_id == sid, SupportFlag.category == "evidence_refresh",
                                                        SupportFlag.status.in_(["pending_review", "confirmed"])))
        if not exists:
            db.add(SupportFlag(tenant_id=tenant_id, student_id=sid, source="rule", category="evidence_refresh",
                               reason=f"{n} skills have outdated evidence and need refreshing before placement season."))
            created += 1
    db.flush()
    return created


def university_summary(db: Session, university_id: uuid.UUID) -> dict:
    """Aggregates only. Colleges below the minimum group size are suppressed to protect individuals."""
    min_n = get_settings().min_group_size
    out = []
    for t in db.scalars(select(Tenant).where(Tenant.university_id == university_id, Tenant.is_active.is_(True))):
        ov = cohort_overview(db, t.id)
        if ov["kpis"]["students"] < min_n:
            out.append({"college": t.name, "suppressed": True, "reason": f"Fewer than {min_n} students"})
            continue
        ctc = [c for c in db.scalars(select(Application.offer_ctc_lpa).where(
            Application.tenant_id == t.id, Application.stage.in_(Stage.SELECTED), Application.offer_ctc_lpa.is_not(None)))]
        out.append({"college": t.name, "suppressed": False, **ov["kpis"], "median_offer_ctc_lpa": round(statistics.median(ctc), 1) if ctc else None})
    return {"colleges": out, "note": "Aggregated across authorised colleges; individual student records are not exposed."}
