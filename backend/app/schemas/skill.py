import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas import ORMModel
from app.schemas.evidence import EvidenceOut


class SkillCreate(BaseModel):
    name: str
    category: str = "technical"
    validity_days: int = Field(default=365, ge=30, le=1825)


class SkillUpdate(BaseModel):
    name: str | None = None
    category: str | None = None
    validity_days: int | None = Field(default=None, ge=30, le=1825)
    is_active: bool | None = None


class SkillOut(ORMModel):
    id: uuid.UUID
    tenant_id: uuid.UUID | None
    name: str
    category: str
    validity_days: int
    is_active: bool


class ClaimSkill(BaseModel):
    skill_id: uuid.UUID


class StudentSkillOut(BaseModel):
    id: uuid.UUID
    skill_id: uuid.UUID
    skill_name: str
    category: str
    state: str
    state_label: str
    self_reported: bool
    last_verified_at: datetime | None
    last_checked: str
    expires_at: datetime | None
    evidence: list[EvidenceOut] = []
