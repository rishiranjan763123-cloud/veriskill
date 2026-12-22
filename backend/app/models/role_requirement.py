import uuid

from sqlalchemy import ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TimestampMixin
from app.models.skill import Skill


class JobRole(Base, IdMixin, TimestampMixin):
    """Target role (global when tenant_id is NULL)."""

    __tablename__ = "job_roles"

    tenant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("tenants.id"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    requirements: Mapped[list["RoleRequirement"]] = relationship(
        back_populates="role", cascade="all, delete-orphan", lazy="selectin"
    )


class RoleRequirement(Base, IdMixin, TimestampMixin):
    """importance (1-3) is shown openly to students and recruiters; there are no hidden weights."""

    __tablename__ = "role_requirements"

    tenant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("tenants.id"), nullable=True, index=True)
    role_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("job_roles.id"), index=True)
    skill_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("skills.id"))
    importance: Mapped[int] = mapped_column(Integer, default=2)

    role: Mapped[JobRole] = relationship(back_populates="requirements")
    skill: Mapped[Skill] = relationship(lazy="joined")
