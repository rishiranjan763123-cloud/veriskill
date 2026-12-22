def skills_by_name(client, h):
    return {s["skill_name"]: s for s in client.get("/api/v1/skills/me", headers=h).json()}


def test_student_sees_states_exactly_as_designed(client, world):
    s = skills_by_name(client, world["h"](world["rahul"].user))
    assert s["Python"]["state_label"] == "Verified" and s["Python"]["evidence"][0]["source"].startswith("GitHub")
    assert s["SQL"]["state_label"] == "Verified"
    assert s["Cloud deployment"]["state_label"] == "Claimed" and s["Cloud deployment"]["evidence"] == []
    assert s["Java"]["state_label"] == "Refresh due"


def test_student_supplied_evidence_needs_officer_review(client, world):
    hs, ho = world["h"](world["rahul"].user), world["h"](world["officer"])
    cloud = skills_by_name(client, hs)["Cloud deployment"]
    r = client.post("/api/v1/evidence", json={"student_skill_id": cloud["id"], "type": "certificate", "source": "Coursera", "title": "Cloud practitioner"}, headers=hs)
    assert r.status_code == 201 and r.json()["status"] == "pending"
    assert skills_by_name(client, hs)["Cloud deployment"]["state"] == "claimed"  # not verified yet
    pending = client.get("/api/v1/evidence/pending", headers=ho).json()
    assert any(p["id"] == r.json()["id"] for p in pending)
    rev = client.post(f"/api/v1/evidence/{r.json()['id']}/review", json={"accept": True, "note": "Certificate checked"}, headers=ho)
    assert rev.status_code == 200 and rev.json()["status"] == "accepted" and rev.json()["expires_at"]
    assert skills_by_name(client, hs)["Cloud deployment"]["state"] == "verified"


def test_students_cannot_self_accept_or_use_platform_evidence_types(client, world):
    hs = world["h"](world["rahul"].user)
    cloud = skills_by_name(client, hs)["Cloud deployment"]
    r = client.post("/api/v1/evidence", json={"student_skill_id": cloud["id"], "type": "assessment", "source": "me", "title": "fake 100%"}, headers=hs)
    assert r.status_code == 422
    assert client.post(f"/api/v1/evidence/{cloud['id']}/review", json={"accept": True}, headers=hs).status_code == 403


def test_claim_a_skill_and_withdraw_pending_evidence(client, world):
    hs = world["h"](world["rahul"].user)
    taxonomy = client.get("/api/v1/skills", headers=hs).json()
    docker = next(s for s in taxonomy if s["name"] == "Docker")
    claimed = client.post("/api/v1/skills/me", json={"skill_id": docker["id"]}, headers=hs)
    assert claimed.status_code == 201 and claimed.json()["state"] == "claimed"
    ev = client.post("/api/v1/evidence", json={"student_skill_id": claimed.json()["id"], "type": "project", "source": "GitHub", "title": "Dockerised API"}, headers=hs)
    assert client.delete(f"/api/v1/evidence/{ev.json()['id']}", headers=hs).status_code == 204


def test_officer_taxonomy_is_editable_for_own_skills_only(client, world):
    ho = world["h"](world["officer"])
    new = client.post("/api/v1/skills", json={"name": "Kubernetes", "category": "technical", "validity_days": 180}, headers=ho)
    assert new.status_code == 201
    assert client.post("/api/v1/skills", json={"name": "kubernetes"}, headers=ho).status_code == 409
    assert client.patch(f"/api/v1/skills/{new.json()['id']}", json={"validity_days": 200}, headers=ho).json()["validity_days"] == 200
    global_skill = next(s for s in client.get("/api/v1/skills/catalog", headers=ho).json() if s["tenant_id"] is None)
    assert client.patch(f"/api/v1/skills/{global_skill['id']}", json={"name": "Hacked"}, headers=ho).status_code == 404
