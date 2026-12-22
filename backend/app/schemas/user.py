import uuid

from pydantic import BaseModel, EmailStr, Field

from app.schemas import ORMModel


class UserOut(ORMModel):
    id: uuid.UUID
    tenant_id: uuid.UUID | None
    role: str
    email: EmailStr
    full_name: str
    company_name: str | None = None
    status: str


class RecruiterCreate(BaseModel):
    email: EmailStr
    full_name: str
    company_name: str
    password: str = Field(min_length=8)
