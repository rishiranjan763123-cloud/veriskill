import random
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest, NotFound
from app.models.assessment import Assessment, AssessmentAttempt, Question
from app.models.evidence import EvidenceType
from app.models.student import StudentProfile
from app.services import evidence_service, skill_state_service
from app.utils.dates import utcnow


def grade(questions: list[Question], answers: dict[str, str]) -> tuple[int, int, dict]:
    """Returns (score, max_score, topic_breakdown). Marks lost per topic feed the mock report."""
    score = max_score = 0
    topics: dict[str, dict] = {}
    for q in questions:
        max_score += q.marks
        given = (answers.get(str(q.id)) or "").strip().lower()
        correct = bool(given) and given == (q.answer or "").strip().lower()
        t = topics.setdefault(q.topic or "general", {"correct": 0, "total": 0, "marks_lost": 0, "skill_id": str(q.skill_id) if q.skill_id else None})
        t["total"] += 1
        if correct:
            score += q.marks
            t["correct"] += 1
        else:
            t["marks_lost"] += q.marks
    return score, max_score, topics


def start_attempt(db: Session, student: StudentProfile, assessment: Assessment) -> tuple[AssessmentAttempt, list[Question]]:
    """Each student/retake gets a different random draw from the approved questions in the bank."""
    if not assessment.is_active:
        raise BadRequest("This assessment is not active")
    pool = list(db.scalars(select(Question).where(
        Question.bank_id == assessment.bank_id, Question.status == "approved", Question.tenant_id == student.tenant_id)))
    if len(pool) < 1:
        raise BadRequest("This assessment has no approved questions yet")
    prior = db.scalar(select(func.count()).select_from(AssessmentAttempt).where(
        AssessmentAttempt.student_id == student.id, AssessmentAttempt.assessment_id == assessment.id)) or 0
    seed = f"{student.id}:{assessment.id}:{prior}"
    chosen = random.Random(seed).sample(pool, min(assessment.num_questions, len(pool)))
    attempt = AssessmentAttempt(
        tenant_id=student.tenant_id, student_id=student.id, assessment_id=assessment.id,
        question_ids=[str(q.id) for q in chosen], retake_no=prior + 1, started_at=utcnow())
    db.add(attempt)
    db.flush()
    return attempt, chosen


def attempt_questions(db: Session, attempt: AssessmentAttempt) -> list[Question]:
    ids = [uuid.UUID(i) for i in attempt.question_ids]
    by_id = {q.id: q for q in db.scalars(select(Question).where(Question.id.in_(ids)))}
    return [by_id[i] for i in ids if i in by_id]


def submit_attempt(db: Session, attempt: AssessmentAttempt, answers: dict[str, str], student: StudentProfile) -> AssessmentAttempt:
    if attempt.status == "submitted":
        raise BadRequest("This attempt was already submitted")
    assessment = db.get(Assessment, attempt.assessment_id)
    if not assessment:
        raise NotFound("Assessment not found")
    questions = attempt_questions(db, attempt)
    valid_ids = {str(q.id) for q in questions}
    attempt.answers = {k: v for k, v in answers.items() if k in valid_ids}
    attempt.score, attempt.max_score, attempt.topic_breakdown = grade(questions, attempt.answers)
    attempt.status, attempt.submitted_at = "submitted", utcnow()
    pct = 100 * attempt.score / attempt.max_score if attempt.max_score else 0
    if assessment.skill_id and pct >= assessment.pass_percent:
        ss = skill_state_service.ensure_student_skill(db, tenant_id=student.tenant_id, student_id=student.id, skill_id=assessment.skill_id)
        evidence_service.add_evidence(
            db, student_skill=ss, type=EvidenceType.ASSESSMENT, source=f"Assessment · {assessment.title}",
            title=f"{assessment.title} ({round(pct)}%)", score=attempt.score, max_score=attempt.max_score,
            details={"attempt_id": str(attempt.id), "retake_no": attempt.retake_no}, actor=student.user)
    return attempt


def result(attempt: AssessmentAttempt, assessment: Assessment) -> dict:
    pct = round(100 * attempt.score / attempt.max_score, 1) if attempt.max_score else None
    return {"attempt_id": attempt.id, "assessment_id": attempt.assessment_id, "status": attempt.status,
            "retake_no": attempt.retake_no, "score": attempt.score, "max_score": attempt.max_score, "percent": pct,
            "passed": (pct >= assessment.pass_percent) if pct is not None else None,
            "topic_breakdown": attempt.topic_breakdown, "submitted_at": attempt.submitted_at}
