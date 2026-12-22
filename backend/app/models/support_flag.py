import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin


class SupportFlag(Base, IdMixin, TimestampMixin, TenantMixin):
    """Suggestion that a student may need support. Never shown to the student until an officer confirms it."""

    __tablename__ = "support_flags"

    student_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_profiles.id"), index=True)
    source: Mapped[str] = mapped_column(String(20))  # rule | ai | officer
    category: Mapped[str] = mapped_column(String(40), default="readiness")
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="pending_review", index=True)  # pending_review|confirmed|dismissed
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    visible_to_student: Mapped[bool] = mapped_column(Boolean, default=False)
