
from fastapi import APIRouter, Depends

from app.ai.explanations import summarize_cohort_gaps
from app.api.deps import DbSession, OfficerUser, aggregate_db, get_current_user
from app.models.user import User
from app.schemas.analytics import CohortOverview
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/cohort", response_model=CohortOverview)
def cohort(db: DbSession, officer: OfficerUser, batch: int | None = None, branch: str | None = None):
    return analytics_service.cohort_overview(db, officer.tenant_id, batch, branch)


@router.get("/heatmap")
def heatmap(db: DbSession, officer: OfficerUser, batch: int | None = None):
    return analytics_service.heatmap(db, officer.tenant_id, batch)


@router.get("/mock")
def mock(db: DbSession, officer: OfficerUser):
    return analytics_service.mock_summary(db, officer.tenant_id)


@router.get("/gap-summary")
def gap_summary(db: DbSession, officer: OfficerUser):
    gaps = analytics_service.skill_gaps(db, officer.tenant_id)
    result = summarize_cohort_gaps(db, tenant_id=officer.tenant_id, gaps=gaps, actor_id=officer.id)
    db.commit()
    return result


@router.get("/university")
def university(db=Depends(aggregate_db), user: User = Depends(get_current_user)):
    return analytics_service.university_summary(db, user.university_id)
