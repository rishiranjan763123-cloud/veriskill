from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest
from app.models.evidence import EvidenceStatus, EvidenceType
from app.models.skill import SkillState, StudentSkill
from app.models.student import StudentProfile
from app.services import export_service
from app.utils.dates import utcnow


def build_resume(db: Session, student: StudentProfile) -> dict:
    """Generated only from the profile and accepted evidence; no PDF upload needed."""
    rows = list(db.scalars(select(StudentSkill).where(StudentSkill.student_id == student.id)))
    verified, self_reported, projects = [], [], []
    for ss in rows:
        accepted = sorted((e for e in ss.evidence if e.status == EvidenceStatus.ACCEPTED), key=lambda e: e.verified_at or utcnow(), reverse=True)
        if ss.state == SkillState.VERIFIED and accepted:
            e = accepted[0]
            verified.append({"name": ss.skill.name, "evidence": e.source, "date": e.verified_at.date().isoformat() if e.verified_at else ""})
        elif ss.state == SkillState.CLAIMED:
            self_reported.append(ss.skill.name)
        projects += [{"title": e.title, "source": e.source} for e in accepted if e.type == EvidenceType.PROJECT]
    return {"name": student.user.full_name, "email": student.user.email, "phone": student.phone, "program": student.program,
            "branch": student.branch, "batch": student.batch, "cgpa": student.cgpa, "interests": student.interests,
            "verified_skills": sorted(verified, key=lambda s: s["name"]), "self_reported": sorted(self_reported),
            "projects": projects, "generated_on": utcnow().date().isoformat()}


def render(db: Session, student: StudentProfile, fmt: str) -> tuple[bytes, str, str]:
    r = build_resume(db, student)
    filename = f"resume-{student.roll_no}.{fmt}"
    if fmt == "html":
        return export_service.render_html("resume.html", r=r).encode(), export_service.CONTENT_TYPES["html"], filename
    if fmt != "pdf":
        raise BadRequest("format must be pdf or html")
    head = f"{r['program']} {r['branch']} | Batch {r['batch']}" + (f" | CGPA {r['cgpa']}" if r["cgpa"] else "") + f" | {r['email']}"
    blocks: list[tuple] = [("paragraph", head), ("heading", "Verified skills")]
    blocks.append(("bullets", [f"{s['name']} - {s['evidence']} ({s['date']})" for s in r["verified_skills"]] or ["No verified skills yet."]))
    if r["self_reported"]:
        blocks += [("heading", "Self-reported skills"), ("paragraph", ", ".join(r["self_reported"]))]
    if r["projects"]:
        blocks += [("heading", "Projects"), ("bullets", [f"{p['title']} - {p['source']}" for p in r["projects"]])]
    return export_service.build_pdf(r["name"], blocks), export_service.CONTENT_TYPES["pdf"], filename
