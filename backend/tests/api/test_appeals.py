from tests.api.test_drives import setup_drive


def failing_ananya(client, world, db):
    ho, did = setup_drive(client, world)
    world["ananya"].cgpa = 6.5
    world["ananya"].backlogs = 0
    db.commit()
    client.post(f"/api/v1/drives/{did}/publish", headers=ho)
    return ho, did, world["h"](world["ananya"].user)


def test_eligibility_appeal_approved_by_officer_makes_student_eligible(client, world, db):
    ho, did, hs = failing_ananya(client, world, db)
    failed = client.get(f"/api/v1/drives/{did}/eligibility/me", headers=hs).json()["failed_rules"]
    rule_id = failed[0]["rule_id"]
    a = client.post("/api/v1/appeals", json={"kind": "eligibility", "drive_id": did, "failed_rule": rule_id, "reason": "My updated marksheet shows 7.2"}, headers=hs)
    assert a.status_code == 201 and a.json()["status"] == "pending"
    assert client.post("/api/v1/appeals", json={"kind": "eligibility", "drive_id": did, "failed_rule": rule_id, "reason": "again"}, headers=hs).status_code == 409
    assert client.post("/api/v1/applications", json={"drive_id": did}, headers=hs).status_code == 400
    queue = client.get("/api/v1/appeals", headers=ho).json()
    assert len(queue) == 1
    assert client.post(f"/api/v1/appeals/{a.json()['id']}/decide", json={"approve": True, "note": "Marksheet verified"}, headers=hs).status_code == 403
    d = client.post(f"/api/v1/appeals/{a.json()['id']}/decide", json={"approve": True, "note": "Marksheet verified"}, headers=ho)
    assert d.status_code == 200 and d.json()["status"] == "approved"
    now = client.get(f"/api/v1/drives/{did}/eligibility/me", headers=hs).json()
    assert now["eligible"] is True and now["overridden"] is True and now["passed_rules"] is False and now["rule_version"] == 1
    assert client.post("/api/v1/applications", json={"drive_id": did}, headers=hs).status_code == 201
    assert client.post(f"/api/v1/appeals/{a.json()['id']}/decide", json={"approve": False, "note": "x"}, headers=ho).status_code == 400  # already decided


def test_rejected_appeal_changes_nothing(client, world, db):
    ho, did, hs = failing_ananya(client, world, db)
    rule_id = client.get(f"/api/v1/drives/{did}/eligibility/me", headers=hs).json()["failed_rules"][0]["rule_id"]
    a = client.post("/api/v1/appeals", json={"kind": "eligibility", "drive_id": did, "failed_rule": rule_id, "reason": "please"}, headers=hs).json()
    client.post(f"/api/v1/appeals/{a['id']}/decide", json={"approve": False, "note": "No document attached"}, headers=ho)
    assert client.get(f"/api/v1/drives/{did}/eligibility/me", headers=hs).json()["eligible"] is False


def test_appeal_must_target_a_rule_the_student_actually_failed(client, world, db):
    ho, did, hs = failing_ananya(client, world, db)
    r = client.post("/api/v1/appeals", json={"kind": "eligibility", "drive_id": did, "failed_rule": "branches_2", "reason": "x"}, headers=hs)
    assert r.status_code == 400 and "failed_rules" in str(r.json()["error"]["details"])


def test_profile_correction_goes_through_officer_approval(client, world):
    hs, ho = world["h"](world["rahul"].user), world["h"](world["officer"])
    a = client.post("/api/v1/appeals", json={"kind": "profile_correction", "reason": "Result updated", "payload": {"field": "cgpa", "value": 8.6}}, headers=hs).json()
    assert client.get("/api/v1/students/me", headers=hs).json()["cgpa"] == 8.1  # unchanged until approved
    client.post(f"/api/v1/appeals/{a['id']}/decide", json={"approve": True, "note": "Verified with exam cell"}, headers=ho)
    assert client.get("/api/v1/students/me", headers=hs).json()["cgpa"] == 8.6
    log = client.get("/api/v1/audit?action=appeal.decide", headers=ho).json()["items"][0]
    assert log["before"] == {"cgpa": 8.1}
    bad = client.post("/api/v1/appeals", json={"kind": "profile_correction", "reason": "x", "payload": {"field": "email", "value": "a"}}, headers=hs)
    assert bad.status_code == 400
