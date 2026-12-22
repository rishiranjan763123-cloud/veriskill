import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.evidence import Evidence, EvidenceStatus
from app.models.skill import Skill, SkillState, StudentSkill
from app.utils.dates import as_utc, humanize_age, utcnow

STATE_LABELS = {SkillState.CLAIMED: "Claimed", SkillState.VERIFIED: "Verified", SkillState.EXPIRED: "Refresh due"}


@dataclass
class StateResult:
    state: str
    last_verified_at: datetime | None
    expires_at: datetime | None


def compute_state(evidence: list[Evidence], now: datetime | None = None) -> StateResult:
    """Claimed: no accepted evidence. Verified: accepted evidence still within validity.
    Expired: accepted evidence exists but all of it is past its expiry date."""
    now = now or utcnow()
    accepted = [e for e in evidence if e.status == EvidenceStatus.ACCEPTED]
    if not accepted:
        return StateResult(SkillState.CLAIMED, None, None)
    fresh = [e for e in accepted if e.expires_at is None or as_utc(e.expires_at) > now]
    pool = fresh or accepted
    last = max((as_utc(e.verified_at) for e in pool if e.verified_at), default=None)
    expiries = [as_utc(e.expires_at) for e in pool if e.expires_at]
    expires = max(expiries) if expiries else None
    return StateResult(SkillState.VERIFIED if fresh else SkillState.EXPIRED, last, expires)


def recompute(db: Session, ss: StudentSkill, now: datetime | None = None) -> StudentSkill:
    result = compute_state(list(ss.evidence), now)
    ss.state, ss.last_verified_at, ss.expires_at = result.state, result.last_verified_at, result.expires_at
    return ss


def ensure_student_skill(
    db: Session, *, tenant_id: uuid.UUID, student_id: uuid.UUID, skill_id: uuid.UUID, self_reported: bool = False
) -> StudentSkill:
    ss = db.scalar(select(StudentSkill).where(StudentSkill.student_id == student_id, StudentSkill.skill_id == skill_id))
    if ss:
        return ss
    ss = StudentSkill(tenant_id=tenant_id, student_id=student_id, skill_id=skill_id, self_reported=self_reported)
    db.add(ss)
    db.flush()
    db.refresh(ss, attribute_names=["skill", "evidence"])
    return ss


def refresh_all(db: Session, tenant_id: uuid.UUID, now: datetime | None = None) -> int:
    """Nightly job: flips Verified to Refresh due when evidence ages out. Returns number changed."""
    changed = 0
    rows = db.scalars(select(StudentSkill).where(StudentSkill.tenant_id == tenant_id, StudentSkill.state != SkillState.CLAIMED))
    for ss in rows:
        before = ss.state
        recompute(db, ss, now)
        changed += int(ss.state != before)
    return changed


def serialize_student_skill(ss: StudentSkill, include_evidence: bool = True) -> dict:
    from app.schemas.evidence import EvidenceOut

    skill: Skill = ss.skill
    return {
        "id": ss.id, "skill_id": ss.skill_id, "skill_name": skill.name, "category": skill.category,
        "state": ss.state, "state_label": STATE_LABELS[ss.state], "self_reported": ss.self_reported,
        "last_verified_at": ss.last_verified_at, "last_checked": humanize_age(ss.last_verified_at) if ss.last_verified_at else "-",
        "expires_at": ss.expires_at,
        "evidence": [EvidenceOut.model_validate(e) for e in ss.evidence] if include_evidence else [],
    }
