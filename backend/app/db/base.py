import importlib
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

from app.utils.dates import utcnow


class Base(DeclarativeBase):
    pass


class IdMixin:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class TenantMixin:
    """Every tenant-owned table carries tenant_id; it is filtered in services and enforced by RLS."""

    @declared_attr
    def tenant_id(cls) -> Mapped[uuid.UUID]:
        return mapped_column(Uuid, ForeignKey("tenants.id"), nullable=False, index=True)


MODEL_MODULES = [
    "tenant", "user", "student", "consent", "skill", "evidence", "integration", "assessment",
    "mock_drive", "role_requirement", "learning", "company", "drive", "eligibility", "appeal",
    "application", "support_flag", "fairness", "audit_log", "ai_log",
]


def import_all_models() -> None:
    for name in MODEL_MODULES:
        importlib.import_module(f"app.models.{name}")
