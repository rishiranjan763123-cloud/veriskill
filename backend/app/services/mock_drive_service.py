import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest, NotFound
from app.models.assessment import Assessment, AssessmentAttempt, Question
from app.models.mock_drive import MockDrive, MockReport, MockRound
from app.models.student import StudentProfile
from app.models.support_flag import SupportFlag
from app.models.user import User
from app.services import assessment_service, audit_service
from app.utils.dates import utcnow

ROUNDS = [(1, "aptitude"), (2, "machine"), (3, "interview")]
INTERVIEW_CRITERIA = {
    "technical_depth": "Technical depth", "structure": "Answer structure", "communication": "Communication",
    "problem_solving": "Problem solving", "trade_offs": "Explaining trade-offs",
}
RUBRIC_MAX = 5


def start_report(db: Session, student: StudentProfile, drive: MockDrive) -> MockReport:
    prior = db.scalar(select(func.count()).select_from(MockReport).where(
        MockReport.student_id == student.id, MockReport.mock_drive_id == drive.id)) or 0
    open_report = db.scalar(select(MockReport).where(
        MockReport.student_id == student.id, MockReport.mock_drive_id == drive.id, MockReport.status == "in_progress"))
    if open_report:
        return open_report
    report = MockReport(tenant_id=student.tenant_id, student_id=student.id, mock_drive_id=drive.id, retake_no=prior + 1)
    db.add(report)
    db.flush()
    for no, kind in ROUNDS:
        db.add(MockRound(tenant_id=student.tenant_id, report_id=report.id, round_no=no, kind=kind,
                         max_score=RUBRIC_MAX * len(INTERVIEW_CRITERIA) if kind == "interview" else None))
    db.flush()
    return report


def _rounds(db: Session, report: MockReport) -> list[MockRound]:
    return list(db.scalars(select(MockRound).where(MockRound.report_id == report.id).order_by(MockRound.round_no)))


def _round(db: Session, report: MockReport, no: int) -> MockRound:
    rnd = next((r for r in _rounds(db, report) if r.round_no == no), None)
    if not rnd:
        raise NotFound("Round not found")
    return rnd


def start_round(db: Session, report: MockReport, no: int, student: StudentProfile) -> dict:
    if report.status != "in_progress":
        raise BadRequest("This mock drive run is already complete")
    drive = db.get(MockDrive, report.mock_drive_id)
    rounds = _rounds(db, report)
    rnd = next((r for r in rounds if r.round_no == no), None)
    if not rnd:
        raise NotFound("Round not found")
    if any(r.round_no < no and r.status not in ("completed", "awaiting_review") for r in rounds):
        raise BadRequest("Finish the earlier rounds first")
    if rnd.status not in ("pending", "in_progress"):
        raise BadRequest("This round is already submitted")
    cfg = drive.config or {}
    if rnd.kind in ("aptitude", "machine"):
        aid = cfg.get("aptitude_assessment_id" if rnd.kind == "aptitude" else "machine_assessment_id")
        assessment = db.get(Assessment, uuid.UUID(aid)) if aid else None
        if not assessment:
            raise BadRequest("This mock drive has no assessment configured for the round")
        if rnd.attempt_id:
            attempt = db.get(AssessmentAttempt, rnd.attempt_id)
            questions = assessment_service.attempt_questions(db, attempt)
        else:
            attempt, questions = assessment_service.start_attempt(db, student, assessment)
            rnd.attempt_id = attempt.id
        rnd.status = "in_progress"
        return {"round_no": no, "kind": rnd.kind, "attempt_id": attempt.id, "duration_minutes": assessment.duration_minutes,
                "questions": [{"id": q.id, "type": q.type, "prompt": q.prompt, "options": q.options, "topic": q.topic, "marks": q.marks} for q in questions]}
    ids = [uuid.UUID(i) for i in cfg.get("interview_question_ids", [])]
    qs = list(db.scalars(select(Question).where(Question.id.in_(ids), Question.status == "approved"))) if ids else []
    if not qs:
        raise BadRequest("No approved interview questions are configured")
    rnd.status = "in_progress"
    return {"round_no": no, "kind": "interview", "questions": [{"id": q.id, "prompt": q.prompt, "topic": q.topic} for q in qs]}


def submit_round(db: Session, report: MockReport, no: int, answers: dict[str, str], student: StudentProfile) -> MockRound:
    rnd = _round(db, report, no)
    if rnd.status != "in_progress":
        raise BadRequest("Start the round before submitting it")
    if rnd.kind in ("aptitude", "machine"):
        attempt = db.get(AssessmentAttempt, rnd.attempt_id)
        assessment_service.submit_attempt(db, attempt, answers, student)
        rnd.score, rnd.max_score, rnd.status = attempt.score, attempt.max_score, "completed"
    else:
        rnd.answers, rnd.status = answers, "awaiting_review"  # an officer scores the interview with the rubric
    _maybe_finalize(db, report)
    return rnd


def score_interview(db: Session, report: MockReport, rubric: dict[str, int], officer: User, note: str | None, ip: str | None = None) -> MockReport:
    rnd = _round(db, report, 3)
    if rnd.status != "awaiting_review":
        raise BadRequest("The interview round is not waiting for review")
    unknown = set(rubric) - set(INTERVIEW_CRITERIA)
    if unknown or any(not 0 <= v <= RUBRIC_MAX for v in rubric.values()):
        raise BadRequest(f"Rubric criteria must be from {sorted(INTERVIEW_CRITERIA)} with scores 0-{RUBRIC_MAX}")
    full = {k: rubric.get(k, 0) for k in INTERVIEW_CRITERIA}
    rnd.rubric = {**full, "note": note}
    rnd.score, rnd.max_score, rnd.status, rnd.reviewed_by = sum(full.values()), RUBRIC_MAX * len(INTERVIEW_CRITERIA), "completed", officer.id
    audit_service.log(db, actor=officer, action="mock.interview_scored", entity_type="mock_report", entity_id=report.id,
                      after={"score": rnd.score}, ip=ip)
    _maybe_finalize(db, report)
    return report


def _maybe_finalize(db: Session, report: MockReport) -> None:
    rounds = _rounds(db, report)
    if any(r.status != "completed" for r in rounds):
        return
    total = sum(r.score or 0 for r in rounds)
    max_total = sum(r.max_score or 0 for r in rounds)
    report.overall_pct = round(100 * total / max_total, 1) if max_total else 0.0
    report.rounds_summary = [
        {"round_no": r.round_no, "kind": r.kind, "score": r.score, "max_score": r.max_score,
         "pct": round(100 * r.score / r.max_score, 1) if r.max_score else None} for r in rounds]
    weak: list[dict] = []
    for r in rounds:
        if r.attempt_id:
            attempt = db.get(AssessmentAttempt, r.attempt_id)
            for topic, t in (attempt.topic_breakdown or {}).items():
                if t["marks_lost"] > 0:
                    weak.append({"topic": topic, "round": r.kind, "marks_lost": t["marks_lost"], "skill_id": t.get("skill_id"),
                                 "accuracy_pct": round(100 * t["correct"] / t["total"]) if t["total"] else 0})
        elif r.kind == "interview":
            for key, label in INTERVIEW_CRITERIA.items():
                got = (r.rubric or {}).get(key, 0)
                if got <= 2:
                    weak.append({"topic": label, "round": "interview", "marks_lost": RUBRIC_MAX - got, "skill_id": None, "accuracy_pct": None})
    report.weak_topics = sorted(weak, key=lambda w: -w["marks_lost"])[:8]
    report.status, report.completed_at = "completed", utcnow()
    if report.overall_pct < 40:
        exists = db.scalar(select(SupportFlag.id).where(SupportFlag.student_id == report.student_id,
                                                        SupportFlag.category == "mock_drive", SupportFlag.status == "pending_review"))
        if not exists:  # a suggestion for an officer only; the student sees nothing until an officer confirms it
            db.add(SupportFlag(tenant_id=report.tenant_id, student_id=report.student_id, source="rule", category="mock_drive",
                               reason=f"Mock drive result {report.overall_pct}% (attempt {report.retake_no}); weakest areas: "
                                      f"{', '.join(w['topic'] for w in report.weak_topics[:3]) or 'n/a'}"))


def retake_history(db: Session, student_id: uuid.UUID, mock_drive_id: uuid.UUID | None = None) -> list[MockReport]:
    stmt = select(MockReport).where(MockReport.student_id == student_id).order_by(MockReport.created_at.desc())
    if mock_drive_id:
        stmt = stmt.where(MockReport.mock_drive_id == mock_drive_id)
    return list(db.scalars(stmt))
