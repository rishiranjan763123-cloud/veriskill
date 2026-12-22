import uuid
from datetime import date

from sqlalchemy import JSON, Date, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TenantMixin, TimestampMixin


class LearningPlan(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "learning_plans"

    student_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("student_profiles.id"), index=True)
    role_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("job_roles.id"))
    source_report_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("mock_reports.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | completed | archived
    details: Mapped[dict] = mapped_column(JSON, default=dict)  # baseline_coverage / current_coverage (0-1)

    steps: Mapped[list["LearningStep"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan", order_by="LearningStep.order_no", lazy="selectin"
    )


class LearningStep(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "learning_steps"

    plan_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("learning_plans.id"), index=True)
    order_no: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(20))  # practice | project | reassess
    skill_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("skills.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="todo")  # todo | next | in_progress | complete
    evidence_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("evidence.id"), nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)

    plan: Mapped[LearningPlan] = relationship(back_populates="steps")
