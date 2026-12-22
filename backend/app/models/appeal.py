import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin


class AppealKind:
    ELIGIBILITY = "eligibility"
    PROFILE_CORRECTION = "profile_correction"


class Appeal(Base, IdMixin, TimestampMixin, TenantMixin):
    """Student dispute: an eligibility rule, or a correction to an officer-owned profile field."""

    __tablename__ = "appeals"

    student_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_profiles.id"), index=True)
    drive_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("drives.id"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(30), default=AppealKind.ELIGIBILITY)
    failed_rule: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reason: Mapped[str] = mapped_column(Text)
    attachments: Mapped[list] = mapped_column(JSON, default=list)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)  # e.g. {"field": "cgpa", "value": 7.4}
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)  # pending|approved|rejected
    decided_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
