import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin
from app.utils.dates import utcnow


class EligibilityRuleSet(Base, IdMixin, TimestampMixin, TenantMixin):
    """Immutable, numbered. Decisions always reference the version that produced them."""

    __tablename__ = "eligibility_rule_sets"
    __table_args__ = (UniqueConstraint("drive_id", "version"),)

    drive_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drives.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    rules: Mapped[list] = mapped_column(JSON, default=list)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)


class EligibilityResult(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "eligibility_results"
    __table_args__ = (UniqueConstraint("drive_id", "student_id"),)

    drive_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drives.id"), index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_profiles.id"), index=True)
    rule_version: Mapped[int] = mapped_column(Integer)
    passed: Mapped[bool] = mapped_column(Boolean)
    failed_rules: Mapped[list] = mapped_column(JSON, default=list)
    overridden: Mapped[bool] = mapped_column(Boolean, default=False)  # approved appeal
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    @property
    def is_eligible(self) -> bool:
        return self.passed or self.overridden
