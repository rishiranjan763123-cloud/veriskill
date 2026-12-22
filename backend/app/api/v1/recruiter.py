import uuid

from fastapi import APIRouter, Query, Request
from sqlalchemy import or_, select

from app.api.deps import DbSession, RecruiterUser, client_ip
from app.core.errors import NotFound
from app.models.role_requirement import JobRole
from app.schemas.recruiter import CandidateDetail, CandidateList
from app.services import recruiter_match_service

router = APIRouter(prefix="/recruiter", tags=["recruiter"])


def _role(db, role_id: uuid.UUID, tenant_id) -> JobRole:
    role = db.get(JobRole, role_id)
    if not role or role.tenant_id not in (None, tenant_id):
        raise NotFound("Role not found")
    return role


@router.get("/roles")
def roles(db: DbSession, recruiter: RecruiterUser):
    rows = db.scalars(select(JobRole).where(or_(JobRole.tenant_id.is_(None), JobRole.tenant_id == recruiter.tenant_id)).order_by(JobRole.name))
    return [{"id": r.id, "name": r.name, "requirements": [{"skill": q.skill.name, "importance": q.importance} for q in r.requirements]} for r in rows]


@router.get("/roles/{role_id}/candidates", response_model=CandidateList)
def candidates(role_id: uuid.UUID, db: DbSession, recruiter: RecruiterUser, sort: str = Query("name", pattern="^(name|matched_skills)$"),
               verified_only: bool = False):
    """Only students shared by the college AND consented by the student appear. Ordering is neutral unless you pick another."""
    return recruiter_match_service.candidates_for_role(db, recruiter, _role(db, role_id, recruiter.tenant_id), sort, verified_only)


@router.get("/candidates/{student_id}", response_model=CandidateDetail)
def candidate(student_id: uuid.UUID, request: Request, db: DbSession, recruiter: RecruiterUser, role_id: uuid.UUID | None = None):
    role = _role(db, role_id, recruiter.tenant_id) if role_id else None
    detail = recruiter_match_service.candidate_detail(db, recruiter, student_id, role, client_ip(request))
    db.commit()  # persists the access-log audit entry
    return detail
