import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin


class QuestionBank(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "question_banks"

    name: Mapped[str] = mapped_column(String(200))
    type: Mapped[str] = mapped_column(String(30))  # aptitude | technical | communication | interview
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)


class Question(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "questions"

    bank_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("question_banks.id"), index=True)
    type: Mapped[str] = mapped_column(String(30))
    prompt: Mapped[str] = mapped_column(Text)
    options: Mapped[list] = mapped_column(JSON, default=list)
    answer: Mapped[str | None] = mapped_column(String(500), nullable=True)
    topic: Mapped[str] = mapped_column(String(120), default="general")
    difficulty: Mapped[str] = mapped_column(String(20), default="medium")
    skill_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("skills.id"), nullable=True)
    marks: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="approved", index=True)  # approved | pending_review | rejected
    source: Mapped[str] = mapped_column(String(20), default="manual")  # manual | ai | template
    rubric_hint: Mapped[str | None] = mapped_column(Text, nullable=True)


class Assessment(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "assessments"

    title: Mapped[str] = mapped_column(String(200))
    type: Mapped[str] = mapped_column(String(30))
    bank_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("question_banks.id"))
    num_questions: Mapped[int] = mapped_column(Integer, default=10)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30)
    skill_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("skills.id"), nullable=True)
    pass_percent: Mapped[int] = mapped_column(Integer, default=60)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AssessmentAttempt(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "assessment_attempts"

    student_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_profiles.id"), index=True)
    assessment_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assessments.id"), index=True)
    question_ids: Mapped[list] = mapped_column(JSON, default=list)
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    topic_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="in_progress")  # in_progress | submitted
    retake_no: Mapped[int] = mapped_column(Integer, default=1)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
