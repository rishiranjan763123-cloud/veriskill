from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mock_drive import MockReport, MockRound
from app.services.mock_drive_service import INTERVIEW_CRITERIA


def build_report(db: Session, report: MockReport) -> dict:
    """Round scores, weak topics (with where marks were lost) and comparison with the previous run."""
    rounds = list(db.scalars(select(MockRound).where(MockRound.report_id == report.id).order_by(MockRound.round_no)))
    rows = []
    for r in rounds:
        row = {"round_no": r.round_no, "kind": r.kind, "status": r.status, "score": r.score, "max_score": r.max_score,
               "pct": round(100 * r.score / r.max_score, 1) if r.score is not None and r.max_score else None}
        if r.kind == "interview" and r.rubric:
            row["rubric"] = {INTERVIEW_CRITERIA[k]: v for k, v in r.rubric.items() if k in INTERVIEW_CRITERIA}
        rows.append(row)
    previous = db.scalar(select(MockReport).where(
        MockReport.student_id == report.student_id, MockReport.mock_drive_id == report.mock_drive_id,
        MockReport.status == "completed", MockReport.retake_no < report.retake_no).order_by(MockReport.retake_no.desc()))
    comparison = None
    if previous and report.overall_pct is not None and previous.overall_pct is not None:
        comparison = {"previous_retake_no": previous.retake_no, "previous_overall_pct": previous.overall_pct,
                      "change_pts": round(report.overall_pct - previous.overall_pct, 1)}
    focus = report.weak_topics[0]["topic"] if report.weak_topics else None
    next_step = (f"Next suggested loop: practise {focus} → complete a small project → add evidence → retake the mock drive to see what changed."
                 if focus else "Keep your evidence fresh and retake the mock drive when you add new proof.")
    return {"id": report.id, "mock_drive_id": report.mock_drive_id, "retake_no": report.retake_no, "status": report.status,
            "overall_pct": report.overall_pct, "completed_at": report.completed_at, "rounds": rows,
            "weak_topics": report.weak_topics, "comparison": comparison, "next_step": next_step,
            "note": "Practice result for learning. It is not a hiring decision."}
