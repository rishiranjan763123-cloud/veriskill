from datetime import timedelta

from app.models.evidence import Evidence
from app.services.skill_state_service import compute_state
from app.utils.dates import utcnow


def ev(status="accepted", verified_days_ago=10, expires_in_days=355):
    now = utcnow()
    return Evidence(status=status, verified_at=now - timedelta(days=verified_days_ago), expires_at=now + timedelta(days=expires_in_days))


def test_no_evidence_is_claimed():
    assert compute_state([]).state == "claimed"


def test_pending_or_rejected_evidence_does_not_verify():
    assert compute_state([ev("pending"), ev("rejected")]).state == "claimed"


def test_fresh_accepted_evidence_is_verified():
    r = compute_state([ev()])
    assert r.state == "verified" and r.last_verified_at is not None and r.expires_at is not None


def test_all_expired_becomes_refresh_due():
    assert compute_state([ev(verified_days_ago=500, expires_in_days=-135)]).state == "expired"


def test_one_fresh_item_keeps_skill_verified():
    assert compute_state([ev(verified_days_ago=500, expires_in_days=-135), ev()]).state == "verified"
