RULES = [{"type": "min_cgpa", "value": 7.0}, {"type": "branches", "value": ["CSE", "IT"]}, {"type": "max_backlogs", "value": 0}]


def setup_drive(client, world):
    ho, did = world["h"](world["officer"]), str(world["drive"].id)
    r = client.post(f"/api/v1/drives/{did}/rules", json={"rules": RULES}, headers=ho)
    assert r.status_code == 201 and r.json()["version"] == 1
    return ho, did


def test_publish_requires_rules(client, world):
    ho = world["h"](world["officer"])
    r = client.post(f"/api/v1/drives/{world['drive'].id}/publish", headers=ho)
    assert r.status_code == 400 and "rules" in r.json()["error"]["message"].lower()


def test_rule_versions_are_immutable_and_numbered(client, world):
    ho, did = setup_drive(client, world)
    v2 = client.post(f"/api/v1/drives/{did}/rules", json={"rules": [{"type": "min_cgpa", "value": 8.0}]}, headers=ho)
    assert v2.json()["version"] == 2
    versions = client.get(f"/api/v1/drives/{did}/rules", headers=ho).json()
    assert [v["version"] for v in versions] == [2, 1] and versions[1]["rules"][0]["value"] == 7.0


def test_student_sees_specific_failed_rule(client, world, db):
    ho, did = setup_drive(client, world)
    world["ananya"].cgpa, world["ananya"].backlogs = 6.4, 1
    db.commit()
    client.post(f"/api/v1/drives/{did}/publish", headers=ho)
    r = client.get(f"/api/v1/drives/{did}/eligibility/me", headers=world["h"](world["ananya"].user))
    body = r.json()
    assert body["eligible"] is False and body["rule_version"] == 1
    rules = {f["type"]: f for f in body["failed_rules"]}
    assert "6.4" in rules["min_cgpa"]["message"] and "7.0" in rules["min_cgpa"]["message"]
    assert "backlogs" in rules["max_backlogs"]["message"].lower()


def test_apply_flow_respects_eligibility(client, world, db):
    ho, did = setup_drive(client, world)
    world["ananya"].cgpa = 6.0
    db.commit()
    client.post(f"/api/v1/drives/{did}/publish", headers=ho)
    bad = client.post("/api/v1/applications", json={"drive_id": did}, headers=world["h"](world["ananya"].user))
    assert bad.status_code == 400 and "not eligible" in bad.json()["error"]["message"]
    ok = client.post("/api/v1/applications", json={"drive_id": did}, headers=world["h"](world["rahul"].user))
    assert ok.status_code == 201 and ok.json()["stage"] == "applied"
    assert client.post("/api/v1/applications", json={"drive_id": did}, headers=world["h"](world["rahul"].user)).status_code == 409


def test_drafts_are_hidden_from_students_and_stage_changes_are_officer_only(client, world):
    ho, did = setup_drive(client, world)
    hs = world["h"](world["rahul"].user)
    assert client.get("/api/v1/drives", headers=hs).json() == []
    assert client.get(f"/api/v1/drives/{did}", headers=hs).status_code == 404
    client.post(f"/api/v1/drives/{did}/publish", headers=ho)
    assert len(client.get("/api/v1/drives", headers=hs).json()) == 1
    app_id = client.post("/api/v1/applications", json={"drive_id": did}, headers=hs).json()["id"]
    assert client.patch(f"/api/v1/applications/{app_id}", json={"stage": "offered"}, headers=hs).status_code == 403
    r = client.patch(f"/api/v1/applications/{app_id}", json={"stage": "shortlisted"}, headers=ho)
    assert r.status_code == 200 and r.json()["stage"] == "shortlisted"
    assert client.patch(f"/api/v1/applications/{app_id}", json={"stage": "bogus"}, headers=ho).status_code == 400
    audit = client.get("/api/v1/audit?action=application.stage", headers=ho).json()
    assert audit["total"] == 1 and audit["items"][0]["before"] == {"stage": "applied"}
