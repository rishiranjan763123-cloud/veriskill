import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas import ORMModel


class RuleSetCreate(BaseModel):
    rules: list[dict]


class RuleSetOut(ORMModel):
    id: uuid.UUID
    drive_id: uuid.UUID
    version: int
    rules: list
    created_at: datetime


class EligibilityOut(BaseModel):
    drive_id: uuid.UUID
    student_id: uuid.UUID
    rule_version: int | None
    eligible: bool
    passed_rules: bool
    overridden: bool
    failed_rules: list[dict]
