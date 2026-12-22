import uuid

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DbSession, OfficerUser, StudentUser
from app.core.errors import NotFound
from app.models.assessment import Assessment, AssessmentAttempt, Question, QuestionBank
from app.schemas.assessment import (
    AssessmentCreate,
    AssessmentOut,
    AttemptResult,
    AttemptStartOut,
    BankCreate,
    BankOut,
    QuestionAdminOut,
    QuestionCreate,
    QuestionReview,
    QuestionStudentOut,
    SubmitAnswers,
)
from app.services import assessment_service, audit_service

router = APIRouter(prefix="/assessments", tags=["assessments"])


# ---- officer: banks, questions, assessments ----
@router.post("/banks", response_model=BankOut, status_code=201)
def create_bank(body: BankCreate, db: DbSession, officer: OfficerUser):
    bank = QuestionBank(tenant_id=officer.tenant_id, created_by=officer.id, **body.model_dump())
    db.add(bank)
    db.commit()
    return bank


@router.get("/banks", response_model=list[BankOut])
def list_banks(db: DbSession, officer: OfficerUser):
    return list(db.scalars(select(QuestionBank).where(QuestionBank.tenant_id == officer.tenant_id).order_by(QuestionBank.name)))


@router.post("/banks/{bank_id}/questions", response_model=QuestionAdminOut, status_code=201)
def add_question(bank_id: uuid.UUID, body: QuestionCreate, db: DbSession, officer: OfficerUser):
    bank = db.get(QuestionBank, bank_id)
    if not bank or bank.tenant_id != officer.tenant_id:
        raise NotFound("Question bank not found")
    q = Question(tenant_id=officer.tenant_id, bank_id=bank.id, status="approved", source="manual", **body.model_dump())
    db.add(q)
    db.commit()
    return q


@router.get("/banks/{bank_id}/questions", response_model=list[QuestionAdminOut])
def list_questions(bank_id: uuid.UUID, db: DbSession, officer: OfficerUser):
    return list(db.scalars(select(Question).where(Question.bank_id == bank_id, Question.tenant_id == officer.tenant_id)))


@router.get("/questions/pending", response_model=list[QuestionAdminOut])
def pending_questions(db: DbSession, officer: OfficerUser):
    return list(db.scalars(select(Question).where(Question.tenant_id == officer.tenant_id, Question.status == "pending_review")))


@router.post("/questions/{question_id}/review", response_model=QuestionAdminOut)
def review_question(question_id: uuid.UUID, body: QuestionReview, db: DbSession, officer: OfficerUser):
    """AI-generated questions are never shown to students until an officer approves them."""
    q = db.get(Question, question_id)
    if not q or q.tenant_id != officer.tenant_id:
        raise NotFound("Question not found")
    q.status = "approved" if body.approve else "rejected"
    audit_service.log(db, actor=officer, action="question.review", entity_type="question", entity_id=q.id, after={"status": q.status})
    db.commit()
    return q


@router.post("", response_model=AssessmentOut, status_code=201)
def create_assessment(body: AssessmentCreate, db: DbSession, officer: OfficerUser):
    bank = db.get(QuestionBank, body.bank_id)
    if not bank or bank.tenant_id != officer.tenant_id:
        raise NotFound("Question bank not found")
    a = Assessment(tenant_id=officer.tenant_id, **body.model_dump())
    db.add(a)
    db.commit()
    return a


# ---- student ----
@router.get("", response_model=list[AssessmentOut])
def available(db: DbSession, student: StudentUser):
    return list(db.scalars(select(Assessment).where(Assessment.tenant_id == student.tenant_id, Assessment.is_active.is_(True))))


@router.post("/{assessment_id}/start", response_model=AttemptStartOut)
def start(assessment_id: uuid.UUID, db: DbSession, student: StudentUser):
    a = db.get(Assessment, assessment_id)
    if not a or a.tenant_id != student.tenant_id:
        raise NotFound("Assessment not found")
    attempt, questions = assessment_service.start_attempt(db, student, a)
    db.commit()
    return {"attempt_id": attempt.id, "retake_no": attempt.retake_no, "duration_minutes": a.duration_minutes,
            "questions": [QuestionStudentOut.model_validate(q) for q in questions]}


def _my_attempt(db, student, attempt_id) -> AssessmentAttempt:
    attempt = db.get(AssessmentAttempt, attempt_id)
    if not attempt or attempt.student_id != student.id:
        raise NotFound("Attempt not found")
    return attempt


@router.post("/attempts/{attempt_id}/submit", response_model=AttemptResult)
def submit(attempt_id: uuid.UUID, body: SubmitAnswers, db: DbSession, student: StudentUser):
    attempt = _my_attempt(db, student, attempt_id)
    assessment_service.submit_attempt(db, attempt, body.answers, student)
    db.commit()
    return assessment_service.result(attempt, db.get(Assessment, attempt.assessment_id))


@router.get("/attempts", response_model=list[AttemptResult])
def history(db: DbSession, student: StudentUser):
    attempts = db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.student_id == student.id,
                                                          AssessmentAttempt.status == "submitted").order_by(AssessmentAttempt.submitted_at.desc()))
    return [assessment_service.result(a, db.get(Assessment, a.assessment_id)) for a in attempts]


@router.get("/attempts/{attempt_id}", response_model=AttemptResult)
def attempt_result(attempt_id: uuid.UUID, db: DbSession, student: StudentUser):
    attempt = _my_attempt(db, student, attempt_id)
    return assessment_service.result(attempt, db.get(Assessment, attempt.assessment_id))
