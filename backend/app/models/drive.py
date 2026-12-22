import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin
from app.models.company import Company


class DriveStatus:
    DRAFT = "draft"
    PUBLISHED = "published"
    CLOSED = "closed"


class Drive(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "drives"

    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), index=True)
    role_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("job_roles.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    drive_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    application_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default=DriveStatus.DRAFT, index=True)
    ctc_lpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)

    company: Mapped[Company] = relationship(lazy="joined")
