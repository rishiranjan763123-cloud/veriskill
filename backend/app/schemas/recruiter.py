import uuid

from pydantic import BaseModel


class MatchReason(BaseModel):
    skill: str
    status: str  # verified | outdated | self_reported | missing
    text: str


class CandidateOut(BaseModel):
    student_id: uuid.UUID
    display_name: str
    branch: str
    batch: int
    college: str
    verified_count: int
    required_count: int
    summary: str
    reasons: list[MatchReason]


class CandidateList(BaseModel):
    role_id: uuid.UUID
    role: str
    sort_basis: str  # always disclosed: no hidden ranking
    total: int
    items: list[CandidateOut]
    notice: str


class CandidateDetail(BaseModel):
    student_id: uuid.UUID
    display_name: str
    branch: str
    batch: int
    skills: list[dict]
    reasons: list[MatchReason]
    notice: str
