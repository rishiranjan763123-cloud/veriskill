import uuid

from app.db.session import session_scope
from app.models.student import StudentProfile
from app.services import github_service
from app.workers.celery_app import celery_app


@celery_app.task(name="veriskill.github_sync")
def github_sync(tenant_id: str, student_id: str) -> dict:
    tid = uuid.UUID(tenant_id)
    with session_scope(tid) as db:
        student = db.get(StudentProfile, uuid.UUID(student_id))
        return github_service.sync(db, student)
