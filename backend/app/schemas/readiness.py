import uuid

from pydantic import BaseModel


class EvidenceRef(BaseModel):
    source: str
    title: str
    date: str | None
    score_pct: float | None = None


class CoverageItem(BaseModel):
    skill_id: uuid.UUID
    skill: str
    importance: int
    state: str
    coverage: float
    label: str  # strong | good | build
    evidence: list[EvidenceRef]
    mock_gap: bool = False
    note: str


class ReadinessOut(BaseModel):
    role_id: uuid.UUID
    role: str
    coverage_pct: float
    definition: str
    items: list[CoverageItem]
    strongest: list[str]
    build_next: list[str]
