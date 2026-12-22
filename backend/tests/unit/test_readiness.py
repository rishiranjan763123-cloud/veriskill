from sqlalchemy import select

from app.models.mock_drive import MockReport
from app.models.skill import Skill
from app.services import readiness_service
from app.utils.dates import utcnow


def item(cov, name):
    return next(i for i in cov["items"] if i["skill"] == name)


def test_coverage_uses_evidence_state(db, world):
    cov = readiness_service.role_coverage(db, world["rahul"], world["backend_role"])
    assert "not a probability" in cov["definition"]
    assert item(cov, "Python")["state"] == "verified" and item(cov, "Python")["label"] in ("strong", "good")
    assert item(cov, "Python")["evidence"][0]["source"].startswith("GitHub")
    assert item(cov, "Debugging")["state"] == "missing" and item(cov, "Debugging")["label"] == "build"
    assert 0 < cov["coverage_pct"] < 100
    assert "Debugging" in cov["build_next"] or "Communication" in cov["build_next"]


def test_recent_mock_gap_lowers_a_verified_skill(db, world):
    before = item(readiness_service.role_coverage(db, world["rahul"], world["backend_role"]), "SQL")
    sql = db.scalar(select(Skill).where(Skill.name == "SQL", Skill.tenant_id.is_(None)))
    db.add(MockReport(tenant_id=world["meridian"].id, student_id=world["rahul"].id, mock_drive_id=world["mock_drive"].id, status="completed",
                      overall_pct=62.0, completed_at=utcnow(), weak_topics=[{"topic": "SQL joins", "round": "machine", "marks_lost": 4, "skill_id": str(sql.id)}]))
    db.commit()
    after = item(readiness_service.role_coverage(db, world["rahul"], world["backend_role"]), "SQL")
    assert after["mock_gap"] and after["state"] == "verified"
    assert after["coverage"] < before["coverage"]
    assert "mock drive shows a gap" in after["note"]
