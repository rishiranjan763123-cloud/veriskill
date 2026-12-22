import uuid

from sqlalchemy import Float, ForeignKey, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin


class Stage:
    APPLIED = "applied"
    SHORTLISTED = "shortlisted"
    INTERVIEWING = "interviewing"
    OFFERED = "offered"
    JOINED = "joined"
    REJECTED = "rejected"
    ORDER = [APPLIED, SHORTLISTED, INTERVIEWING, OFFERED, JOINED]
    SELECTED = {OFFERED, JOINED}


class Application(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("drive_id", "student_id"),)

    drive_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drives.id"), index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_profiles.id"), index=True)
    stage: Mapped[str] = mapped_column(String(20), default=Stage.APPLIED, index=True)
    offer_ctc_lpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
