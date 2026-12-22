import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas import ORMModel


class EvidenceCreate(BaseModel):
    student_skill_id: uuid.UUID
    type: str = Field(pattern="^(certificate|project|lab|contest|leetcode|mentor)$")
    source: str
    title: str
    score: float | None = None
    max_score: float | None = None
    artifact_ref: str | None = None
    details: dict = {}


class EvidenceReview(BaseModel):
    accept: bool
    note: str | None = None


class EvidenceOut(ORMModel):
    id: uuid.UUID
    student_skill_id: uuid.UUID
    type: str
    source: str
    title: str
    score: float | None
    max_score: float | None
    artifact_ref: str | None
    details: dict
    status: str
    verified_at: datetime | None
    expires_at: datetime | None
    review_note: str | None = None
