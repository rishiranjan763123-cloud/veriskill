from pydantic import BaseModel


class Kpi(BaseModel):
    students: int
    opted_in: int
    verified_skill_coverage_pct: float
    placed: int
    placement_rate_pct: float
    offers_total: int
    offers_this_month: int
    gap_closed_pts: float
    students_needing_support: int


class SkillGap(BaseModel):
    skill: str
    gap_pct: float


class CohortOverview(BaseModel):
    kpis: Kpi
    skill_gaps: list[SkillGap]
    definitions: dict[str, str]
