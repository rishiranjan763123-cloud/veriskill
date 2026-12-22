from sqlalchemy import select

from app.models.assessment import Question


def answers_for(db, questions, wrong_topics=()):
    ids = [q["id"] for q in questions]
    rows = {str(q.id): q for q in db.scalars(select(Question))}
    return {i: ("WRONG" if rows[i].topic in wrong_topics else rows[i].answer) for i in ids}


def test_full_mock_drive_to_learning_loop(client, world, db):
    hs, ho = world["h"](world["rahul"].user), world["h"](world["officer"])
    mid = str(world["mock_drive"].id)
    run = client.post(f"/api/v1/mock-drives/{mid}/start", headers=hs).json()
    rid = run["report_id"]
    base = f"/api/v1/mock-drives/reports/{rid}/rounds"

    assert client.post(f"{base}/2/start", headers=hs).status_code == 400  # rounds go in order
    r1 = client.post(f"{base}/1/start", headers=hs).json()
    assert all("answer" not in q for q in r1["questions"])  # no answer key leaks
    client.post(f"{base}/1/submit", json={"answers": answers_for(db, r1["questions"])}, headers=hs)
    r2 = client.post(f"{base}/2/start", headers=hs).json()
    client.post(f"{base}/2/submit", json={"answers": answers_for(db, r2["questions"], wrong_topics=("SQL joins",))}, headers=hs)
    r3 = client.post(f"{base}/3/start", headers=hs).json()
    sub = client.post(f"{base}/3/submit", json={"answers": {q["id"]: "my answer" for q in r3["questions"]}}, headers=hs).json()
    assert sub["status"] == "awaiting_review" and sub["report_status"] == "in_progress"

    assert client.post(f"/api/v1/mock-drives/reports/{rid}/interview-score", json={"rubric": {"structure": 2}}, headers=hs).status_code == 403
    scored = client.post(f"/api/v1/mock-drives/reports/{rid}/interview-score",
                         json={"rubric": {"technical_depth": 3, "structure": 2, "communication": 4, "problem_solving": 3, "trade_offs": 2}}, headers=ho)
    assert scored.status_code == 200
    report = client.get(f"/api/v1/mock-drives/reports/{rid}", headers=hs).json()
    assert report["status"] == "completed" and report["overall_pct"] is not None
    interview = next(r for r in report["rounds"] if r["kind"] == "interview")
    assert interview["score"] == 14 and interview["max_score"] == 25  # numeric, not just a label
    assert report["weak_topics"][0]["topic"] == "SQL joins" and report["weak_topics"][0]["marks_lost"] == 4
    assert "SQL joins" in report["next_step"]

    plan = client.post("/api/v1/learning/plans", json={"role_id": str(world["backend_role"].id), "source_report_id": rid}, headers=hs)
    assert plan.status_code == 201
    steps = plan.json()["steps"]
    kinds = [s["kind"] for s in steps]
    assert kinds[-1] == "reassess" and "project" in kinds and steps[0]["status"] == "next"
    assert any("SQL" in s["title"] or "Debugging" in s["title"] for s in steps)

    first = steps[0]
    assert client.post(f"/api/v1/learning/steps/{steps[1]['id']}/complete", json={}, headers=hs).status_code == 400  # not unlocked yet
    done = client.post(f"/api/v1/learning/steps/{first['id']}/complete", json={"score_pct": 90}, headers=hs)
    assert done.status_code == 200 and done.json()["status"] == "complete"
    mine = client.get("/api/v1/learning/plans/me", headers=hs).json()
    assert mine["plan"]["steps"][1]["status"] == "next" and mine["progress"]["steps_done"] == 1
    # practice evidence is only pending, so it cannot verify a skill by itself
    pending = client.get("/api/v1/evidence/pending", headers=ho).json()
    assert any(p["title"] == first["title"] for p in pending)
    last = steps[-1]
    for s in steps[1:-1]:
        client.post(f"/api/v1/learning/steps/{s['id']}/complete", json={"score_pct": 80, "artifact_ref": "https://github.com/rahul/demo"}, headers=hs)
    assert client.post(f"/api/v1/learning/steps/{last['id']}/complete", json={}, headers=hs).status_code == 400  # needs a new mock run


def test_low_mock_result_creates_an_officer_suggestion_students_cannot_see(client, world, db):

    hs, ho = world["h"](world["ananya"].user), world["h"](world["officer"])
    rid = client.post(f"/api/v1/mock-drives/{world['mock_drive'].id}/start", headers=hs).json()["report_id"]
    base = f"/api/v1/mock-drives/reports/{rid}/rounds"
    for n in (1, 2):
        qs = client.post(f"{base}/{n}/start", headers=hs).json()["questions"]
        client.post(f"{base}/{n}/submit", json={"answers": {}}, headers=hs)  # leave everything blank
    qs = client.post(f"{base}/3/start", headers=hs).json()["questions"]
    client.post(f"{base}/3/submit", json={"answers": {}}, headers=hs)
    client.post(f"/api/v1/mock-drives/reports/{rid}/interview-score", json={"rubric": {}}, headers=ho)
    flags = client.get("/api/v1/support-flags", headers=ho).json()
    assert len(flags) == 1 and flags[0]["status"] == "pending_review" and flags[0]["visible_to_student"] is False
    assert client.get("/api/v1/support-flags/me", headers=hs).json() == []  # nothing is shown to the student yet
    client.post(f"/api/v1/support-flags/{flags[0]['id']}/review", json={"confirm": True, "note": "Let's plan a workshop", "share_with_student": True}, headers=ho)
    assert len(client.get("/api/v1/support-flags/me", headers=hs).json()) == 1
