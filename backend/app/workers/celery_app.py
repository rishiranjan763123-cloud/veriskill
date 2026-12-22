from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

_s = get_settings()
celery_app = Celery("veriskill", broker=_s.redis_url, backend=_s.redis_url,
                    include=[
                        "app.workers.tasks.import_students", "app.workers.tasks.github_sync",
                        "app.workers.tasks.code_analysis", "app.workers.tasks.expire_evidence",
                        "app.workers.tasks.generate_reports", "app.workers.tasks.send_notifications",
                    ])
celery_app.conf.update(task_serializer="json", result_serializer="json", accept_content=["json"], timezone="Asia/Kolkata", enable_utc=True)
celery_app.conf.beat_schedule = {
    "expire-evidence-nightly": {"task": "veriskill.expire_evidence", "schedule": crontab(hour=2, minute=0)},
    "deadline-reminders-hourly": {"task": "veriskill.send_deadline_reminders", "schedule": crontab(minute=0)},
}
