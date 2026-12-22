import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest
from app.models.application import Application
from app.models.drive import Drive
from app.models.mock_drive import MockReport
from app.models.skill import SkillState, StudentSkill
from app.models.student import StudentProfile
from app.services import analytics_service


def build(db: Session, tenant_id: uuid.UUID, report_type: str) -> tuple[str, list[dict]]:
    """Returns (title, sections) consumed by export_service for PDF / Excel / HTML."""
    if report_type == "cohort":
        ov = analytics_service.cohort_overview(db, tenant_id)
        mock = analytics_service.mock_summary(db, tenant_id)
        k = ov["kpis"]
        return "Cohort readiness report", [
            {"title": "Key figures", "headers": ["Metric", "Value", "Definition"],
             "rows": [[name, value, ov["definitions"].get(name, "")] for name, value in k.items()]},
            {"title": "Skill gaps", "headers": ["Skill", "Students without verified evidence (%)"],
             "rows": [[g["skill"], g["gap_pct"]] for g in ov["skill_gaps"]], "note": "Shares of opted-in students needing support."},
            {"title": "Mock scores by round", "headers": ["Round", "Average %"], "rows": [[r, v] for r, v in mock["avg_by_round"].items()]},
            {"title": "Weak topics", "headers": ["Topic", "Marks lost"], "rows": [[t["topic"], t["marks_lost"]] for t in mock["weak_topics"]]},
        ]
    if report_type == "placements":
        rows = db.execute(select(Application, StudentProfile, Drive).join(StudentProfile, StudentProfile.id == Application.student_id)
                          .join(Drive, Drive.id == Application.drive_id).where(Application.tenant_id == tenant_id)).all()
        return "Placement outcomes", [{"title": "Applications", "headers": ["Roll no", "Name", "Branch", "Drive", "Stage", "Offer CTC (LPA)"],
                                       "rows": [[s.roll_no, s.user.full_name, s.branch, d.title, a.stage, a.offer_ctc_lpa or ""] for a, s, d in rows]}]
    if report_type == "mock":
        rows = db.execute(select(MockReport, StudentProfile).join(StudentProfile, StudentProfile.id == MockReport.student_id)
                          .where(MockReport.tenant_id == tenant_id, MockReport.status == "completed")).all()
        return "Mock drive results", [{"title": "Reports", "headers": ["Roll no", "Name", "Run", "Overall %", "Weakest topics"],
                                       "rows": [[s.roll_no, s.user.full_name, r.retake_no, r.overall_pct,
                                                 ", ".join(w["topic"] for w in r.weak_topics[:3])] for r, s in rows]}]
    if report_type == "students":
        counts: dict[uuid.UUID, int] = {}
        for sid, state in db.execute(select(StudentSkill.student_id, StudentSkill.state).where(StudentSkill.tenant_id == tenant_id)):
            if state == SkillState.VERIFIED:
                counts[sid] = counts.get(sid, 0) + 1
        students = db.scalars(select(StudentProfile).where(StudentProfile.tenant_id == tenant_id).order_by(StudentProfile.roll_no))
        return "Student roster", [{"title": "Students", "headers": ["Roll no", "Name", "Branch", "Batch", "CGPA", "Backlogs", "Verified skills"],
                                   "rows": [[s.roll_no, s.user.full_name, s.branch, s.batch, s.cgpa or "", s.backlogs, counts.get(s.id, 0)] for s in students]}]
    raise BadRequest("Unknown report type")
