import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.evidence import EvidenceStatus
from app.models.mock_drive import MockReport
from app.models.role_requirement import JobRole
from app.models.skill import SkillState, StudentSkill
from app.models.student import StudentProfile
from app.utils.dates import as_utc, utcnow

STATE_FACTOR = {SkillState.VERIFIED: 1.0, SkillState.EXPIRED: 0.4, SkillState.CLAIMED: 0.15}
DEFINITION = ("Evidence coverage: how much of this role's requirements is backed by fresh, accepted evidence "
              "(freshness and assessment performance both count). It is not a probability of getting hired.")


def _label(c: float) -> str:
    return "strong" if c >= 0.8 else "good" if c >= 0.6 else "build"


def latest_mock_gaps(db: Session, student_id: uuid.UUID) -> tuple[set[str], list[str]]:
    report = db.scalar(select(MockReport).where(MockReport.student_id == student_id, MockReport.status == "completed")
                       .order_by(MockReport.completed_at.desc()))
    if not report:
        return set(), []
    return ({w["skill_id"] for w in report.weak_topics if w.get("skill_id")}, [w["topic"].lower() for w in report.weak_topics])


def role_coverage(db: Session, student: StudentProfile, role: JobRole) -> dict:
    now = utcnow()
    owned = {ss.skill_id: ss for ss in db.scalars(select(StudentSkill).where(StudentSkill.student_id == student.id))}
    gap_ids, gap_topics = latest_mock_gaps(db, student.id)
    items = []
    for req in role.requirements:
        skill, ss = req.skill, owned.get(req.skill_id)
        accepted = sorted((e for e in (ss.evidence if ss else []) if e.status == EvidenceStatus.ACCEPTED),
                          key=lambda e: as_utc(e.verified_at) or now, reverse=True)
        refs = [{"source": e.source, "title": e.title, "date": e.verified_at.date().isoformat() if e.verified_at else None,
                 "score_pct": e.score_pct} for e in accepted[:3]]
        mock_gap = str(req.skill_id) in gap_ids or any(skill.name.lower() in t for t in gap_topics)
        if not ss:
            state, coverage, note = "missing", 0.0, "No evidence yet."
        else:
            state = ss.state
            scores = [e.score_pct for e in accepted if e.score_pct is not None and (e.expires_at is None or as_utc(e.expires_at) > now)]
            base = (0.5 + 0.5 * (sum(scores) / len(scores)) / 100) if scores else 0.85
            coverage = STATE_FACTOR[state] * (base if state == SkillState.VERIFIED else 1.0)
            note = {SkillState.VERIFIED: f"Verified via {refs[0]['source']}" + (f" on {refs[0]['date']}" if refs and refs[0]['date'] else "") if refs else "Verified",
                    SkillState.EXPIRED: "Evidence is outdated; refresh it.",
                    SkillState.CLAIMED: "Self-reported only; add evidence."}[state]
        if mock_gap and state != "missing":
            coverage *= 0.85
            note += " Your latest mock drive shows a gap here."
        coverage = round(coverage, 2)
        items.append({"skill_id": req.skill_id, "skill": skill.name, "importance": req.importance, "state": state,
                      "coverage": coverage, "label": _label(coverage), "evidence": refs, "mock_gap": mock_gap, "note": note})
    total_w = sum(i["importance"] for i in items) or 1
    pct = round(100 * sum(i["importance"] * i["coverage"] for i in items) / total_w, 1)
    build = sorted((i for i in items if i["label"] == "build"), key=lambda i: (-i["importance"], i["coverage"]))
    return {"role_id": role.id, "role": role.name, "coverage_pct": pct, "definition": DEFINITION, "items": items,
            "strongest": [i["skill"] for i in items if i["label"] == "strong"], "build_next": [i["skill"] for i in build[:3]]}
