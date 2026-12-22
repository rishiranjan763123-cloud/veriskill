import uuid

from pydantic import BaseModel

from app.schemas import ORMModel


class FairnessRun(BaseModel):
    drive_id: uuid.UUID | None = None


class FairnessOut(ORMModel):
    id: uuid.UUID
    drive_id: uuid.UUID | None
    dimension: str
    group_label: str
    applicants: int
    selected: int
    selection_rate: float
    ratio_to_best: float | None
    flagged: bool
    insufficient_data: bool
