import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.schemas import ORMModel


class CompanyCreate(BaseModel):
    name: str
    contact_email: str | None = None
    website: str | None = None
    notes: str | None = None


class CompanyOut(ORMModel):
    id: uuid.UUID
    name: str
    contact_email: str | None
    website: str | None


class DriveCreate(BaseModel):
    company_id: uuid.UUID
    role_id: uuid.UUID | None = None
    title: str
    description: str | None = None
    drive_date: date | None = None
    application_deadline: datetime | None = None
    ctc_lpa: float | None = None


class DriveUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    drive_date: date | None = None
    application_deadline: datetime | None = None
    ctc_lpa: float | None = None


class DriveOut(ORMModel):
    id: uuid.UUID
    company_id: uuid.UUID
    role_id: uuid.UUID | None
    title: str
    description: str | None
    drive_date: date | None
    application_deadline: datetime | None
    status: str
    ctc_lpa: float | None
    company: CompanyOut
