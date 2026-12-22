import uuid

from pydantic import BaseModel, EmailStr, Field

from app.schemas import ORMModel


class StudentOut(ORMModel):
    id: uuid.UUID
    user_id: uuid.UUID
    roll_no: str
    branch: str
    program: str
    batch: int
    cgpa: float | None
    backlogs: int
    gender: str | None
    category: str | None
    phone: str | None
    interests: list
    placement_opted_in: bool
    shared_with_recruiters: bool
    full_name: str | None = None
    email: str | None = None


class StudentCreate(BaseModel):
    email: EmailStr
    full_name: str
    roll_no: str
    branch: str
    batch: int
    program: str = "B.Tech"
    cgpa: float | None = Field(default=None, ge=0, le=10)
    backlogs: int = Field(default=0, ge=0)
    gender: str | None = None
    category: str | None = None
    phone: str | None = None


class StudentSelfUpdate(BaseModel):
    """Fields a student may change directly. Officer-owned fields go through a correction request."""

    phone: str | None = None
    interests: list[str] | None = None
    placement_opted_in: bool | None = None


class StudentOfficerUpdate(BaseModel):
    branch: str | None = None
    program: str | None = None
    batch: int | None = None
    cgpa: float | None = Field(default=None, ge=0, le=10)
    backlogs: int | None = Field(default=None, ge=0)
    gender: str | None = None
    category: str | None = None
    shared_with_recruiters: bool | None = None
    placement_opted_in: bool | None = None


class ImportResult(BaseModel):
    created: int
    updated: int
    errors: list[dict]
    job_id: str | None = None
