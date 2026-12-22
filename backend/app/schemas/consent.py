from datetime import datetime

from pydantic import BaseModel

from app.schemas import ORMModel


class ConsentUpdate(BaseModel):
    granted: bool


class ConsentOut(ORMModel):
    scope: str
    granted: bool
    granted_at: datetime | None = None
    revoked_at: datetime | None = None
    policy_version: str
