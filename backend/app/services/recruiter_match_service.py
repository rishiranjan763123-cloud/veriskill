import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Forbidden, NotFound
from app.models.evidence import EvidenceStatus
from app.models.role_requirement import JobRole
from app.models.skill import SkillState, StudentSkill
from app.models.student import StudentProfile
from app.models.tenant import Tenant
from app.models.user import User
from app.services import audit_service, consent_service

NOTICE = "Matching supports recruiter judgment; it does not make a hiring decision. There is no hidden candidate score."


def display_name(full_name: str) -> str:
    parts = full_name.split()
    return f"{parts[0]} {parts[-1][0]}." if len(parts) > 1 else parts[0]


def _shared_students(db: Session, tenant_id: uuid.UUID) -> list[StudentProfile]:
    """Visible only when the college shares the student AND the student's latest recruiter_share consent is granted."""
    students = db.scalars(select(StudentProfile).where(
        StudentProfile.tenant_id == tenant_id, StudentProfile.shared_with_recruiters.is_(True), StudentProfile.placement_opted_in.is_(True)))
    return [s for s in students if consent_service.has_consent(db, s.id, "recruiter_share")]


def _reasons(role: JobRole, owned: dict[uuid.UUID, StudentSkill]) -> list[dict]:
    out = []
    for req in role.requirements:
        ss = owned.get(req.skill_id)
        name = req.skill.name
        if ss and ss.state == SkillState.VERIFIED:
            ev = sorted((e for e in ss.evidence if e.status == EvidenceStatus.ACCEPTED and e.verified_at), key=lambda e: e.verified_at, reverse=True)
            when = ev[0].verified_at.date().isoformat() if ev else "date n/a"
            srcs = ", ".join(dict.fromkeys(e.source for e in ev[:2])) or "accepted evidence"
            out.append({"skill": name, "status": "verified", "text": f"{name}: verified via {srcs} (latest {when})"})
        elif ss and ss.state == SkillState.EXPIRED:
            out.append({"skill": name, "status": "outdated", "text": f"{name}: evidence is outdated; verify in interview"})
        elif ss:
            out.append({"skill": name, "status": "self_reported", "text": f"{name}: self-reported, no evidence yet"})
        else:
            out.append({"skill": name, "status": "missing", "text": f"{name}: no information"})
    return out


def candidates_for_role(db: Session, recruiter: User, role: JobRole, sort: str = "name", verified_only: bool = False) -> dict:
    students = _shared_students(db, recruiter.tenant_id)
    skills = {}
    if students:
        for ss in db.scalars(select(StudentSkill).where(StudentSkill.student_id.in_([s.id for s in students]))):
            skills.setdefault(ss.student_id, {})[ss.skill_id] = ss
    college = db.get(Tenant, recruiter.tenant_id).name
    items = []
    for s in students:
        reasons = _reasons(role, skills.get(s.id, {}))
        verified = sum(1 for r in reasons if r["status"] == "verified")
        if verified_only and verified == 0:
            continue
        items.append({"student_id": s.id, "display_name": display_name(s.user.full_name), "branch": s.branch, "batch": s.batch,
                      "college": college, "verified_count": verified, "required_count": len(reasons),
                      "summary": f"{verified} of {len(reasons)} required skills verified", "reasons": reasons})
    if sort == "matched_skills":
        items.sort(key=lambda i: (-i["verified_count"], i["display_name"]))
        basis = "Sorted by number of matched verified skills (shown on each card). No other ranking is applied."
    else:
        items.sort(key=lambda i: i["display_name"])
        basis = "Alphabetical by name (neutral order). No ranking is applied."
    return {"role_id": role.id, "role": role.name, "sort_basis": basis, "total": len(items), "items": items, "notice": NOTICE}


def candidate_detail(db: Session, recruiter: User, student_id: uuid.UUID, role: JobRole | None, ip: str | None = None) -> dict:
    student = db.get(StudentProfile, student_id)
    if not student or student.tenant_id != recruiter.tenant_id:
        raise NotFound("Candidate not found")
    if not (student.shared_with_recruiters and consent_service.has_consent(db, student.id, "recruiter_share")):
        raise Forbidden("This student has not shared their profile with recruiters")
    owned = {ss.skill_id: ss for ss in db.scalars(select(StudentSkill).where(StudentSkill.student_id == student.id))}
    skills = []
    for ss in owned.values():
        if ss.state == SkillState.CLAIMED:
            continue  # only evidence-backed or outdated items are shown
        skills.append({"skill": ss.skill.name, "status": ss.state, "last_verified": ss.last_verified_at,
                       "evidence": [{"source": e.source, "title": e.title, "date": e.verified_at, "score_pct": e.score_pct}
                                    for e in ss.evidence if e.status == EvidenceStatus.ACCEPTED]})
    audit_service.log(db, actor=recruiter, action="recruiter.view_candidate", entity_type="student", entity_id=student.id, ip=ip)
    return {"student_id": student.id, "display_name": display_name(student.user.full_name), "branch": student.branch,
            "batch": student.batch, "skills": sorted(skills, key=lambda s: s["skill"]),
            "reasons": _reasons(role, owned) if role else [], "notice": NOTICE}
