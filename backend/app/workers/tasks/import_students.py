import uuid

from app.db.session import session_scope
from app.models.user import User
from app.services import student_import_service
from app.utils.csv_utils import read_csv_text
from app.workers.celery_app import celery_app


@celery_app.task(name="veriskill.import_students")
def import_students(tenant_id: str, actor_id: str, csv_text: str) -> dict:
    tid = uuid.UUID(tenant_id)
    with session_scope(tid) as db:
        actor = db.get(User, uuid.UUID(actor_id))
        return student_import_service.import_roster(db, tid, read_csv_text(csv_text), actor)
