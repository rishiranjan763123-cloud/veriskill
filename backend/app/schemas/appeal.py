import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas import ORMModel


class AppealCreate(BaseModel):
    kind: str = "eligibility"  # eligibility | profile_correction
    drive_id: uuid.UUID | None = None
    failed_rule: str | None = None
    reason: str
    attachments: list[str] = []
    payload: dict = {}  # profile_correction: {"field": "cgpa", "value": 7.4}


class AppealDecision(BaseModel):
    approve: bool
    note: str


class AppealOut(ORMModel):
    id: uuid.UUID
    student_id: uuid.UUID
    drive_id: uuid.UUID | None
    kind: str
    failed_rule: str | None
    reason: str
    attachments: list
    payload: dict
    status: str
    decision_note: str | None
    decided_at: datetime | None
    created_at: datetime
