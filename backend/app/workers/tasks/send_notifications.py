from datetime import timedelta

from sqlalchemy import select

from app.db.session import session_scope
from app.models.drive import Drive, DriveStatus
from app.models.tenant import Tenant
from app.services import notification_service
from app.utils.dates import utcnow
from app.workers.celery_app import celery_app


@celery_app.task(name="veriskill.send_deadline_reminders")
def send_deadline_reminders() -> int:
    """Reminds eligible students who have not applied when a deadline is within 24 hours."""
    now, sent = utcnow(), 0
    with session_scope(bypass=True) as db:
        tenant_ids = list(db.scalars(select(Tenant.id).where(Tenant.is_active.is_(True))))
    for tid in tenant_ids:
        with session_scope(tid) as db:
            drives = db.scalars(select(Drive).where(
                Drive.tenant_id == tid, Drive.status == DriveStatus.PUBLISHED,
                Drive.application_deadline > now, Drive.application_deadline < now + timedelta(hours=24)))
            for drive in drives:
                sent += notification_service.remind_unapplied(db, drive)
    return sent
