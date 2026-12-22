import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas import ORMModel


class BankCreate(BaseModel):
    name: str
    type: str = Field(pattern="^(aptitude|technical|communication|interview)$")


class BankOut(ORMModel):
    id: uuid.UUID
    name: str
    type: str


class QuestionCreate(BaseModel):
    type: str
    prompt: str
    options: list[str] = []
    answer: str | None = None
    topic: str = "general"
    difficulty: str = "medium"
    skill_id: uuid.UUID | None = None
    marks: int = Field(default=1, ge=1, le=10)
    rubric_hint: str | None = None


class QuestionAdminOut(ORMModel):
    id: uuid.UUID
    bank_id: uuid.UUID
    type: str
    prompt: str
    options: list
    answer: str | None
    topic: str
    difficulty: str
    skill_id: uuid.UUID | None
    marks: int
    status: str
    source: str


class QuestionStudentOut(ORMModel):
    """No answer key, no rubric."""

    id: uuid.UUID
    type: str
    prompt: str
    options: list
    topic: str
    marks: int


class QuestionReview(BaseModel):
    approve: bool


class AssessmentCreate(BaseModel):
    title: str
    type: str
    bank_id: uuid.UUID
    num_questions: int = Field(default=10, ge=1, le=100)
    duration_minutes: int = Field(default=30, ge=5, le=240)
    skill_id: uuid.UUID | None = None
    pass_percent: int = Field(default=60, ge=1, le=100)


class AssessmentOut(ORMModel):
    id: uuid.UUID
    title: str
    type: str
    bank_id: uuid.UUID
    num_questions: int
    duration_minutes: int
    skill_id: uuid.UUID | None
    pass_percent: int
    is_active: bool


class AttemptStartOut(BaseModel):
    attempt_id: uuid.UUID
    retake_no: int
    duration_minutes: int
    questions: list[QuestionStudentOut]


class SubmitAnswers(BaseModel):
    answers: dict[str, str]


class AttemptResult(BaseModel):
    attempt_id: uuid.UUID
    assessment_id: uuid.UUID
    status: str
    retake_no: int
    score: int | None
    max_score: int | None
    percent: float | None
    passed: bool | None
    topic_breakdown: dict
    submitted_at: datetime | None
