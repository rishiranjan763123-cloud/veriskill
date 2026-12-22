import uuid

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin


class FairnessReport(Base, IdMixin, TimestampMixin, TenantMixin):
    """Selection-rate comparison per group. A flag is a prompt for investigation, not a conclusion."""

    __tablename__ = "fairness_reports"

    drive_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("drives.id"), nullable=True, index=True)
    dimension: Mapped[str] = mapped_column(String(20))  # gender | category | branch
    group_label: Mapped[str] = mapped_column(String(80))
    applicants: Mapped[int] = mapped_column(Integer)
    selected: Mapped[int] = mapped_column(Integer)
    selection_rate: Mapped[float] = mapped_column(Float)
    ratio_to_best: Mapped[float | None] = mapped_column(Float, nullable=True)
    flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    insufficient_data: Mapped[bool] = mapped_column(Boolean, default=False)
