import uuid

from pydantic import BaseModel, EmailStr, Field

from app.schemas import ORMModel


class TenantCreate(BaseModel):
    name: str
    slug: str = Field(pattern=r"^[a-z0-9-]{3,80}$")
    university_id: uuid.UUID | None = None
    officer_email: EmailStr
    officer_name: str
    officer_password: str = Field(min_length=8)


class TenantUpdate(BaseModel):
    settings: dict | None = None
    is_active: bool | None = None
    name: str | None = None


class TenantOut(ORMModel):
    id: uuid.UUID
    name: str
    slug: str
    university_id: uuid.UUID | None
    is_active: bool
    settings: dict
