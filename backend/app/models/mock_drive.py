import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin


class MockDrive(Base, IdMixin, TimestampMixin, TenantMixin):
    """Officer-managed template: which assessments and interview questions make up the three rounds."""

    __tablename__ = "mock_drives"

    title: Mapped[str] = mapped_column(String(200))
    role_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("job_roles.id"), nullable=True)
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)


class MockReport(Base, IdMixin, TimestampMixin, TenantMixin):
    """One student's run of a mock drive (retake_no counts runs)."""

    __tablename__ = "mock_reports"

    student_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_profiles.id"), index=True)
    mock_drive_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("mock_drives.id"), index=True)
    retake_no: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="in_progress")
    overall_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    rounds_summary: Mapped[list] = mapped_column(JSON, default=list)
    weak_topics: Mapped[list] = mapped_column(JSON, default=list)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MockRound(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "mock_rounds"

    report_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("mock_reports.id"), index=True)
    round_no: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20))  # aptitude | machine | interview
    attempt_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("assessment_attempts.id"), nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    rubric: Mapped[dict] = mapped_column(JSON, default=dict)
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|in_progress|awaiting_review|completed
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
