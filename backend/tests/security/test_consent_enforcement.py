from sqlalchemy import select

from app.core.security import encrypt_secret
from app.models.integration import Integration
from app.utils.dates import utcnow


def names(client, world):
    r = client.get(f"/api/v1/recruiter/roles/{world['backend_role'].id}/candidates", headers=world["h"](world["recruiter"]))
    return {c["display_name"] for c in r.json()["items"]}


def test_revoking_recruiter_consent_hides_student_immediately(client, world):
    assert "Ananya M." in names(client, world)
    client.put("/api/v1/students/me/consents/recruiter_share", json={"granted": False}, headers=world["h"](world["ananya"].user))
    assert "Ananya M." not in names(client, world)
    r = client.get(f"/api/v1/recruiter/candidates/{world['ananya'].id}", headers=world["h"](world["recruiter"]))
    assert r.status_code == 403
    client.put("/api/v1/students/me/consents/recruiter_share", json={"granted": True}, headers=world["h"](world["ananya"].user))
    assert "Ananya M." in names(client, world)


def test_college_sharing_switch_alone_is_not_enough(client, world, db):
    world["ananya"].shared_with_recruiters = False  # student consented, college has not approved
    db.commit()
    assert "Ananya M." not in names(client, world)


def test_student_without_consent_row_is_never_shared(client, world, db):
    from app.models.consent import Consent

    for c in db.scalars(select(Consent).where(Consent.student_id == world["rahul"].id, Consent.scope == "recruiter_share")):
        db.delete(c)
    db.commit()
    assert "Rahul K." not in names(client, world)


def test_github_requires_explicit_consent_and_withdrawal_destroys_token(client, world, db):
    hs = world["h"](world["rahul"].user)
    assert client.get("/api/v1/integrations/github/authorize-url", headers=hs).status_code == 403  # no github_import consent yet
    client.put("/api/v1/students/me/consents/github_import", json={"granted": True}, headers=hs)
    db.add(Integration(tenant_id=world["meridian"].id, student_id=world["rahul"].id, provider="github", external_user="rahul",
                       token_encrypted=encrypt_secret("gho_secret"), scopes=["read:user"], connected_at=utcnow()))
    db.commit()
    assert client.get("/api/v1/integrations/github/status", headers=hs).json()["connected"] is True
    client.put("/api/v1/students/me/consents/github_import", json={"granted": False}, headers=hs)
    status = client.get("/api/v1/integrations/github/status", headers=hs).json()
    assert status["connected"] is False
    db.expire_all()
    assert db.scalar(select(Integration)).token_encrypted is None
    assert client.post("/api/v1/integrations/github/sync", headers=hs).status_code == 400


def test_student_can_revoke_github_any_time(client, world, db):
    hs = world["h"](world["rahul"].user)
    client.put("/api/v1/students/me/consents/github_import", json={"granted": True}, headers=hs)
    db.add(Integration(tenant_id=world["meridian"].id, student_id=world["rahul"].id, provider="github", external_user="rahul",
                       token_encrypted=encrypt_secret("gho_secret"), scopes=["read:user"], connected_at=utcnow()))
    db.commit()
    assert client.delete("/api/v1/integrations/github", headers=hs).status_code == 204
    assert client.get("/api/v1/integrations/github/status", headers=hs).json()["connected"] is False
    assert client.delete("/api/v1/integrations/github", headers=hs).status_code == 404


def test_students_see_support_flags_only_after_officer_confirms(client, world, db):
    from app.models.support_flag import SupportFlag

    db.add(SupportFlag(tenant_id=world["meridian"].id, student_id=world["rahul"].id, source="ai", reason="model thinks student is at risk"))
    db.commit()
    assert client.get("/api/v1/support-flags/me", headers=world["h"](world["rahul"].user)).json() == []
