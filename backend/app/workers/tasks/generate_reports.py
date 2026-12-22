import uuid

from app.db.session import session_scope
from app.integrations.storage import get_storage
from app.services import export_service, report_data
from app.workers.celery_app import celery_app


@celery_app.task(name="veriskill.generate_report")
def generate_report(tenant_id: str, report_type: str, fmt: str) -> dict:
    """Builds a large report in the background and stores it; returns the storage key."""
    tid = uuid.UUID(tenant_id)
    with session_scope(tid) as db:
        title, sections = report_data.build(db, tid, report_type)
    data, content_type, ext = export_service.render(title, sections, fmt)
    key = f"{tenant_id}/reports/{report_type}-{uuid.uuid4().hex[:8]}.{ext}"
    get_storage().put_bytes(key, data, content_type)
    return {"key": key, "content_type": content_type}
