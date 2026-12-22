import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.application import Application, Stage
from app.models.fairness import FairnessReport
from app.models.student import StudentProfile

MIN_GROUP = 5
FLAG_RATIO = 0.8  # four-fifths rule of thumb
LIMITATIONS = ("A flag compares selection rates between groups. It is a prompt for an officer to investigate, not proof of bias, "
               "and groups smaller than 5 applicants are not assessed.")


def run(db: Session, tenant_id: uuid.UUID, drive_id: uuid.UUID | None = None) -> list[FairnessReport]:
    stmt = select(Application, StudentProfile).join(StudentProfile, StudentProfile.id == Application.student_id).where(Application.tenant_id == tenant_id)
    if drive_id:
        stmt = stmt.where(Application.drive_id == drive_id)
    pairs = db.execute(stmt).all()
    db.execute(delete(FairnessReport).where(FairnessReport.tenant_id == tenant_id,
                                            FairnessReport.drive_id.is_(None) if drive_id is None else FairnessReport.drive_id == drive_id))
    reports: list[FairnessReport] = []
    for dim in ("gender", "category", "branch"):
        groups: dict[str, list[int]] = {}
        for app_, stu in pairs:
            label = getattr(stu, dim) or "Not recorded"
            g = groups.setdefault(label, [0, 0])
            g[0] += 1
            g[1] += int(app_.stage in Stage.SELECTED)
        rates = {k: v[1] / v[0] for k, v in groups.items() if v[0] >= MIN_GROUP}
        best = max(rates.values(), default=0)
        for label, (applicants, selected) in groups.items():
            enough = applicants >= MIN_GROUP
            rate = selected / applicants if applicants else 0.0
            ratio = (rate / best) if enough and best > 0 else None
            r = FairnessReport(tenant_id=tenant_id, drive_id=drive_id, dimension=dim, group_label=label, applicants=applicants,
                               selected=selected, selection_rate=round(rate, 4), ratio_to_best=round(ratio, 3) if ratio is not None else None,
                               flagged=bool(ratio is not None and ratio < FLAG_RATIO), insufficient_data=not enough)
            db.add(r)
            reports.append(r)
    db.flush()
    return reports


def latest(db: Session, tenant_id: uuid.UUID, drive_id: uuid.UUID | None = None) -> list[FairnessReport]:
    stmt = select(FairnessReport).where(FairnessReport.tenant_id == tenant_id).order_by(FairnessReport.dimension, FairnessReport.group_label)
    stmt = stmt.where(FairnessReport.drive_id.is_(None) if drive_id is None else FairnessReport.drive_id == drive_id)
    return list(db.scalars(stmt))
