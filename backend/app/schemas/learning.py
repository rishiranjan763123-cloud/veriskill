import uuid
from datetime import date

from pydantic import BaseModel, Field

from app.schemas import ORMModel


class PlanCreate(BaseModel):
    role_id: uuid.UUID
    source_report_id: uuid.UUID | None = None


class StepComplete(BaseModel):
    score_pct: float | None = Field(default=None, ge=0, le=100)  # practice sets
    artifact_ref: str | None = None  # project link
    notes: str | None = None


class StepOut(ORMModel):
    id: uuid.UUID
    order_no: int
    title: str
    kind: str
    skill_id: uuid.UUID | None
    status: str
    due_date: date | None
    details: dict


class PlanOut(ORMModel):
    id: uuid.UUID
    role_id: uuid.UUID
    status: str
    details: dict
    steps: list[StepOut]
