import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas import ORMModel


class ApplicationCreate(BaseModel):
    drive_id: uuid.UUID


class ApplicationUpdate(BaseModel):
    stage: str
    offer_ctc_lpa: float | None = None
    notes: str | None = None


class ApplicationOut(ORMModel):
    id: uuid.UUID
    drive_id: uuid.UUID
    student_id: uuid.UUID
    stage: str
    offer_ctc_lpa: float | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
