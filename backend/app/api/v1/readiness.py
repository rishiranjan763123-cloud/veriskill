import uuid

from fastapi import APIRouter
from sqlalchemy import or_, select

from app.ai.explanations import explain_coverage
from app.api.deps import DbSession, OfficerUser, StudentUser
from app.core.errors import NotFound
from app.models.role_requirement import JobRole
from app.models.student import StudentProfile
from app.schemas.readiness import ReadinessOut
from app.services import readiness_service

router = APIRouter(prefix="/readiness", tags=["readiness"])


def _role(db, role_id: uuid.UUID, tenant_id) -> JobRole:
    role = db.get(JobRole, role_id)
    if not role or role.tenant_id not in (None, tenant_id):
        raise NotFound("Role not found")
    return role


@router.get("/roles")
def roles(db: DbSession, student: StudentUser):
    rows = db.scalars(select(JobRole).where(or_(JobRole.tenant_id.is_(None), JobRole.tenant_id == student.tenant_id)).order_by(JobRole.name))
    return [{"id": r.id, "name": r.name, "description": r.description,
             "requirements": [{"skill": q.skill.name, "importance": q.importance} for q in r.requirements]} for r in rows]


@router.get("/me", response_model=ReadinessOut)
def my_readiness(role_id: uuid.UUID, db: DbSession, student: StudentUser):
    return readiness_service.role_coverage(db, student, _role(db, role_id, student.tenant_id))


@router.post("/me/explain")
def explain(role_id: uuid.UUID, db: DbSession, student: StudentUser):
    role = _role(db, role_id, student.tenant_id)
    cov = readiness_service.role_coverage(db, student, role)
    result = explain_coverage(db, tenant_id=student.tenant_id, student_id=student.id, role_name=role.name, items=cov["items"], actor_id=student.user_id)
    db.commit()
    return result


@router.get("/students/{student_id}", response_model=ReadinessOut)
def student_readiness(student_id: uuid.UUID, role_id: uuid.UUID, db: DbSession, officer: OfficerUser):
    s = db.get(StudentProfile, student_id)
    if not s or s.tenant_id != officer.tenant_id:
        raise NotFound("Student not found")
    return readiness_service.role_coverage(db, s, _role(db, role_id, officer.tenant_id))
