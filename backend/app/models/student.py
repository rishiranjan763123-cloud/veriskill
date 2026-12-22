import uuid

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin
from app.models.user import User


class StudentProfile(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "student_profiles"
    __table_args__ = (UniqueConstraint("tenant_id", "roll_no"),)

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), unique=True, index=True)
    roll_no: Mapped[str] = mapped_column(String(50))
    branch: Mapped[str] = mapped_column(String(80), index=True)
    program: Mapped[str] = mapped_column(String(80), default="B.Tech")
    batch: Mapped[int] = mapped_column(Integer, index=True)
    cgpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    backlogs: Mapped[int] = mapped_column(Integer, default=0)
    gender: Mapped[str | None] = mapped_column(String(20), nullable=True)
    category: Mapped[str | None] = mapped_column(String(20), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    interests: Mapped[list] = mapped_column(JSON, default=list)
    placement_opted_in: Mapped[bool] = mapped_column(Boolean, default=True)
    shared_with_recruiters: Mapped[bool] = mapped_column(Boolean, default=False)  # college-level sharing switch

    user: Mapped[User] = relationship(lazy="joined")
