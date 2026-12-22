"""Must pass in CI on every commit: no tenant may read, list, change or export another tenant's data."""
import uuid


def test_other_college_officer_sees_only_own_students(client, world):
    h = world["h"](world["coastal_officer"])
    body = client.get("/api/v1/students", headers=h).json()
    assert body["total"] == 1 and body["items"][0]["roll_no"] == "C-001"
    assert client.get(f"/api/v1/students/{world['rahul'].id}", headers=h).status_code == 404
    assert client.patch(f"/api/v1/students/{world['rahul'].id}", json={"cgpa": 1.0}, headers=h).status_code == 404
    assert client.get(f"/api/v1/skills/students/{world['rahul'].id}", headers=h).status_code == 404
    assert client.get(f"/api/v1/readiness/students/{world['rahul'].id}?role_id={world['backend_role'].id}", headers=h).status_code == 404


def test_drives_rules_eligibility_and_applications_are_tenant_scoped(client, world):
    ho, hc, did = world["h"](world["officer"]), world["h"](world["coastal_officer"]), str(world["drive"].id)
    client.post(f"/api/v1/drives/{did}/rules", json={"rules": [{"type": "min_cgpa", "value": 7}]}, headers=ho)
    assert client.get(f"/api/v1/drives/{did}", headers=hc).status_code == 404
    assert client.get(f"/api/v1/drives/{did}/rules", headers=hc).status_code == 404
    assert client.post(f"/api/v1/drives/{did}/publish", headers=hc).status_code == 404
    assert client.get(f"/api/v1/drives/{did}/eligibility", headers=hc).status_code == 404
    assert client.get("/api/v1/drives", headers=hc).json() == []
    # a student of another college cannot even see that the drive exists
    assert client.get(f"/api/v1/drives/{did}/eligibility/me", headers=world["h"](world["coastal_student"].user)).status_code == 404
    assert client.post("/api/v1/applications", json={"drive_id": did}, headers=world["h"](world["coastal_student"].user)).status_code == 404


def test_appeals_evidence_and_flags_do_not_cross_tenants(client, world):
    hs, ho, hc = world["h"](world["rahul"].user), world["h"](world["officer"]), world["h"](world["coastal_officer"])
    a = client.post("/api/v1/appeals", json={"kind": "profile_correction", "reason": "r", "payload": {"field": "cgpa", "value": 8.2}}, headers=hs).json()
    assert client.get("/api/v1/appeals", headers=hc).json() == []
    assert client.post(f"/api/v1/appeals/{a['id']}/decide", json={"approve": True, "note": "x"}, headers=hc).status_code == 404
    assert client.get("/api/v1/evidence/pending", headers=hc).json() == []
    assert client.post("/api/v1/support-flags", json={"student_id": str(world["rahul"].id), "reason": "x"}, headers=hc).status_code == 404
    assert client.get("/api/v1/applications?drive_id=" + str(world["drive"].id), headers=hc).json() == []
    assert client.get(f"/api/v1/mock-drives/reports?student_id={world['rahul'].id}", headers=hc).json() == []


def test_reports_audit_and_analytics_never_mix_colleges(client, world):
    hc = world["h"](world["coastal_officer"])
    csv_like = client.get("/api/v1/reports/export?type=students&format=html", headers=hc).text
    assert "C-001" in csv_like and "CSE2026-001" not in csv_like and "Rahul" not in csv_like
    assert client.get("/api/v1/analytics/cohort", headers=hc).json()["kpis"]["students"] == 1
    client.post("/api/v1/auth/login", json={"email": "officer@meridian.edu", "password": "Demo@12345"})
    logs = client.get("/api/v1/audit", headers=hc).json()["items"]
    assert all(l["tenant_id"] == str(world["coastal"].id) for l in logs)


def test_recruiter_is_limited_to_their_own_college(client, world, db):
    from app.core.permissions import Role
    from app.core.security import hash_password
    from app.models.user import User

    outsider = User(tenant_id=world["coastal"].id, role=Role.RECRUITER, email="r@other.com", full_name="Other Recruiter", password_hash=hash_password("x" * 10), status="active")
    db.add(outsider)
    db.commit()
    h = world["h"](outsider)
    names = [c["display_name"] for c in client.get(f"/api/v1/recruiter/roles/{world['backend_role'].id}/candidates", headers=h).json()["items"]]
    assert "Rahul K." not in names
    assert client.get(f"/api/v1/recruiter/candidates/{world['rahul'].id}", headers=h).status_code == 404


def test_token_for_wrong_tenant_is_rejected(client, world):
    from app.core.security import create_access_token

    forged = create_access_token(world["officer"].id, "officer", world["coastal"].id)  # real user id, someone else's tenant
    assert client.get("/api/v1/students", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    assert client.get(f"/api/v1/students/{uuid.uuid4()}", headers=world["h"](world["officer"])).status_code == 404
