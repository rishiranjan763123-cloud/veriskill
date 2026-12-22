import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas import ORMModel


class MockDriveCreate(BaseModel):
    title: str
    role_id: uuid.UUID | None = None
    aptitude_assessment_id: uuid.UUID
    machine_assessment_id: uuid.UUID
    interview_question_ids: list[uuid.UUID] = []


class MockDriveOut(ORMModel):
    id: uuid.UUID
    title: str
    role_id: uuid.UUID | None
    config: dict
    status: str


class RoundSubmit(BaseModel):
    answers: dict[str, str]


class InterviewScore(BaseModel):
    rubric: dict[str, int]  # criterion -> 0..5
    note: str | None = None


class InterviewGenerate(BaseModel):
    role_name: str
    skills: list[str]
    count: int = 5


class MockReportSummary(ORMModel):
    id: uuid.UUID
    mock_drive_id: uuid.UUID
    retake_no: int
    status: str
    overall_pct: float | None
    completed_at: datetime | None
