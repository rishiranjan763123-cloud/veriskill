import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin


class SkillState:
    CLAIMED = "claimed"
    VERIFIED = "verified"
    EXPIRED = "expired"  # shown to students as "Refresh due"


class SkillCategory:
    TECHNICAL = "technical"
    COMMUNICATION = "communication"
    APTITUDE = "aptitude"
    ROLE_SPECIFIC = "role_specific"


class Skill(Base, IdMixin, TimestampMixin):
    """Taxonomy entry. tenant_id NULL = global default; tenants may add their own."""

    __tablename__ = "skills"

    tenant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("tenants.id"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    category: Mapped[str] = mapped_column(String(40), default=SkillCategory.TECHNICAL)
    validity_days: Mapped[int] = mapped_column(Integer, default=365)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class StudentSkill(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "student_skills"
    __table_args__ = (UniqueConstraint("student_id", "skill_id"),)

    student_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_profiles.id"), index=True)
    skill_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("skills.id"), index=True)
    state: Mapped[str] = mapped_column(String(20), default=SkillState.CLAIMED, index=True)
    self_reported: Mapped[bool] = mapped_column(Boolean, default=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    skill: Mapped[Skill] = relationship(lazy="joined")
    evidence: Mapped[list["Evidence"]] = relationship(  # noqa: F821
        back_populates="student_skill", cascade="all, delete-orphan", lazy="selectin"
    )
