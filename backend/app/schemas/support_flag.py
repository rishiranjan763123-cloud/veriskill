import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas import ORMModel


class FlagCreate(BaseModel):
    student_id: uuid.UUID
    category: str = "readiness"
    reason: str


class FlagReview(BaseModel):
    confirm: bool
    note: str | None = None
    share_with_student: bool = False


class FlagOut(ORMModel):
    id: uuid.UUID
    student_id: uuid.UUID
    source: str
    category: str
    reason: str
    status: str
    review_note: str | None
    visible_to_student: bool
    created_at: datetime
