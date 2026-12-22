import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin
from app.models.skill import StudentSkill


class EvidenceType:
    ASSESSMENT = "assessment"
    GITHUB = "github"
    LEETCODE = "leetcode"
    CERTIFICATE = "certificate"
    PROJECT = "project"
    LAB = "lab"
    CONTEST = "contest"
    MENTOR = "mentor"


class EvidenceStatus:
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Evidence(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "evidence"

    student_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_profiles.id"), index=True)
    student_skill_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_skills.id"), index=True)
    type: Mapped[str] = mapped_column(String(30))
    source: Mapped[str] = mapped_column(String(200))
    title: Mapped[str] = mapped_column(String(300))
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    artifact_ref: Mapped[str | None] = mapped_column(String(500), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default=EvidenceStatus.PENDING, index=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    student_skill: Mapped[StudentSkill] = relationship(back_populates="evidence")

    @property
    def score_pct(self) -> float | None:
        if self.score is None or not self.max_score:
            return None
        return round(100 * self.score / self.max_score, 1)
