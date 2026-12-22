import uuid

from fastapi import APIRouter

from app.api.deps import DbSession, StudentUser
from app.core.errors import NotFound
from app.models.learning import LearningStep
from app.models.role_requirement import JobRole
from app.schemas.learning import PlanCreate, PlanOut, StepComplete, StepOut
from app.services import learning_plan_service

router = APIRouter(prefix="/learning", tags=["learning"])


@router.post("/plans", response_model=PlanOut, status_code=201)
def create_plan(body: PlanCreate, db: DbSession, student: StudentUser):
    role = db.get(JobRole, body.role_id)
    if not role or role.tenant_id not in (None, student.tenant_id):
        raise NotFound("Role not found")
    plan = learning_plan_service.generate(db, student, role, body.source_report_id)
    db.commit()
    return plan


@router.get("/plans/me")
def my_plan(db: DbSession, student: StudentUser):
    plan = learning_plan_service.active_plan(db, student.id)
    if not plan:
        raise NotFound("No active learning plan. Create one for your target role.")
    return {"plan": PlanOut.model_validate(plan), "progress": learning_plan_service.progress(plan)}


def _step(db, student, step_id: uuid.UUID) -> LearningStep:
    step = db.get(LearningStep, step_id)
    if not step or step.tenant_id != student.tenant_id or step.plan.student_id != student.id:
        raise NotFound("Step not found")
    return step


@router.post("/steps/{step_id}/start", response_model=StepOut)
def start_step(step_id: uuid.UUID, db: DbSession, student: StudentUser):
    step = _step(db, student, step_id)
    if step.status == "next":
        step.status = "in_progress"
        db.commit()
    return step


@router.post("/steps/{step_id}/complete", response_model=StepOut)
def complete_step(step_id: uuid.UUID, body: StepComplete, db: DbSession, student: StudentUser):
    step = learning_plan_service.complete_step(db, student, _step(db, student, step_id), score_pct=body.score_pct,
                                               artifact_ref=body.artifact_ref, notes=body.notes)
    db.commit()
    return step
