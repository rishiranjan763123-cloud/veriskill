from datetime import datetime

from pydantic import BaseModel


class GithubCallback(BaseModel):
    code: str
    state: str


class IntegrationStatus(BaseModel):
    provider: str
    connected: bool
    external_user: str | None = None
    scopes: list[str] = []
    connected_at: datetime | None = None
    last_synced_at: datetime | None = None
