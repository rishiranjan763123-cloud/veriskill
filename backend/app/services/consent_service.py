import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest
from app.models.consent import Consent
from app.models.integration import Integration
from app.utils.dates import utcnow

POLICY_VERSION = "v1"

SCOPES: dict[str, dict] = {
    "data_processing": {
        "label": "Use my profile for learning and placement support",
        "visible_to": ["officer"],
        "required": True,
    },
    "github_import": {
        "label": "Read my public GitHub repositories as skill evidence (read-only)",
        "visible_to": ["officer"],
        "required": False,
    },
    "recruiter_share": {
        "label": "Let authorised recruiters see my verified skills and evidence",
        "visible_to": ["officer", "recruiter"],
        "required": False,
    },
}


def latest_by_scope(db: Session, student_id: uuid.UUID) -> dict[str, Consent]:
    rows = db.scalars(
        select(Consent).where(Consent.student_id == student_id).order_by(Consent.created_at.asc())
    ).all()
    latest: dict[str, Consent] = {}
    for row in rows:
        latest[row.scope] = row  # later rows win
    return latest


def has_consent(db: Session, student_id: uuid.UUID, scope: str) -> bool:
    row = latest_by_scope(db, student_id).get(scope)
    return bool(row and row.granted)


def set_consent(db: Session, *, tenant_id: uuid.UUID, student_id: uuid.UUID, scope: str, granted: bool) -> Consent:
    if scope not in SCOPES:
        raise BadRequest(f"Unknown consent scope '{scope}'", {"allowed": sorted(SCOPES)})
    now = utcnow()
    row = Consent(
        tenant_id=tenant_id, student_id=student_id, scope=scope, granted=granted,
        granted_at=now if granted else None, revoked_at=None if granted else now, policy_version=POLICY_VERSION,
    )
    db.add(row)
    if not granted and scope == "github_import":
        # withdrawing consent revokes the stored GitHub token immediately
        integ = db.scalar(
            select(Integration).where(
                Integration.student_id == student_id, Integration.provider == "github", Integration.revoked_at.is_(None)
            )
        )
        if integ:
            integ.token_encrypted = None
            integ.revoked_at = now
    return row


def current_consents(db: Session, student_id: uuid.UUID) -> list[dict]:
    latest = latest_by_scope(db, student_id)
    out = []
    for scope, meta in SCOPES.items():
        row = latest.get(scope)
        out.append({
            "scope": scope, "label": meta["label"], "visible_to": meta["visible_to"], "required": meta["required"],
            "granted": bool(row and row.granted), "granted_at": row.granted_at if row else None,
            "revoked_at": row.revoked_at if row else None, "policy_version": row.policy_version if row else POLICY_VERSION,
        })
    return out


def visibility_matrix() -> list[dict]:
    """What each role can see, shown to students on the privacy page."""
    return [
        {"data": "Profile (branch, batch, CGPA, backlogs)", "student": True, "officer": True, "recruiter": False},
        {"data": "Verified skills and evidence dates", "student": True, "officer": True, "recruiter": "only with recruiter_share consent"},
        {"data": "Assessment and mock-drive reports", "student": True, "officer": True, "recruiter": False},
        {"data": "Role-relevant evidence summary", "student": True, "officer": True, "recruiter": "only with recruiter_share consent"},
        {"data": "Support flags", "student": "only after officer confirms", "officer": True, "recruiter": False},
    ]
