def candidates(client, world, **params):
    q = "&".join(f"{k}={v}" for k, v in params.items())
    return client.get(f"/api/v1/recruiter/roles/{world['backend_role'].id}/candidates?{q}", headers=world["h"](world["recruiter"]))


def test_shared_students_appear_with_reasons_and_no_hidden_score(client, world):
    r = candidates(client, world)
    assert r.status_code == 200
    body = r.json()
    names = {c["display_name"] for c in body["items"]}
    assert {"Rahul K.", "Ananya M."} <= names
    assert "Alphabetical" in body["sort_basis"] and "no hidden" in body["notice"].lower()
    assert [c["display_name"] for c in body["items"]] == sorted(c["display_name"] for c in body["items"])
    rahul = next(c for c in body["items"] if c["display_name"] == "Rahul K.")
    status = {x["skill"]: x["status"] for x in rahul["reasons"]}
    assert status["Python"] == "verified" and status["SQL"] == "verified" and status["Debugging"] == "missing"
    for c in body["items"]:
        assert not {"score", "rank", "match_score", "rating"} & set(c)
    assert "full_name" not in rahul and "email" not in rahul  # minimal identity before detail view


def test_recruiter_can_sort_by_verified_skills_openly(client, world):
    body = candidates(client, world, sort="matched_skills").json()
    assert "matched verified skills" in body["sort_basis"]
    counts = [c["verified_count"] for c in body["items"]]
    assert counts == sorted(counts, reverse=True)


def test_candidate_detail_hides_claimed_skills_and_logs_access(client, world):
    hr, ho = world["h"](world["recruiter"]), world["h"](world["officer"])
    r = client.get(f"/api/v1/recruiter/candidates/{world['rahul'].id}?role_id={world['backend_role'].id}", headers=hr)
    assert r.status_code == 200
    shown = {s["skill"]: s["status"] for s in r.json()["skills"]}
    assert shown["Python"] == "verified" and "Cloud deployment" not in shown  # self-reported only
    log = client.get("/api/v1/audit?action=recruiter.view_candidate", headers=ho).json()
    assert log["total"] == 1 and log["items"][0]["entity_id"] == str(world["rahul"].id)
