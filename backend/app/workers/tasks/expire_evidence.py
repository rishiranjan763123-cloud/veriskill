from sqlalchemy import select

from app.db.session import session_scope
from app.models.tenant import Tenant
from app.services import skill_state_service
from app.workers.celery_app import celery_app


@celery_app.task(name="veriskill.expire_evidence")
def expire_evidence() -> dict:
    """Nightly: move Verified skills to 'Refresh due' when their evidence ages out."""
    with session_scope(bypass=True) as db:
        tenant_ids = list(db.scalars(select(Tenant.id).where(Tenant.is_active.is_(True))))
    changed = {}
    for tid in tenant_ids:
        with session_scope(tid) as db:
            changed[str(tid)] = skill_state_service.refresh_all(db, tid)
    return changed
