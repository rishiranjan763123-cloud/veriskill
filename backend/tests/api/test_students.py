from pathlib import Path

FIX = Path(__file__).parent.parent / "fixtures"


def test_officer_lists_and_searches_students(client, world):
    r = client.get("/api/v1/students?q=rahul", headers=world["h"](world["officer"]))
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1 and body["items"][0]["full_name"] == "Rahul Kumar"


def test_csv_import_reports_row_errors(client, world):
    files = {"file": ("roster.csv", (FIX / "sample_roster.csv").read_bytes(), "text/csv")}
    r = client.post("/api/v1/students/import", files=files, headers=world["h"](world["officer"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["created"] == 2 and len(body["errors"]) == 1 and body["errors"][0]["row"] == 4
    # re-import updates instead of duplicating
    r2 = client.post("/api/v1/students/import", files={"file": ("roster.csv", (FIX / "sample_roster.csv").read_bytes(), "text/csv")},
                     headers=world["h"](world["officer"]))
    assert r2.json()["created"] == 0 and r2.json()["updated"] == 2


def test_student_updates_own_profile_but_not_officer_fields(client, world):
    h = world["h"](world["rahul"].user)
    ok = client.patch("/api/v1/students/me", json={"interests": ["backend", "databases"], "phone": "9999999999"}, headers=h)
    assert ok.status_code == 200 and ok.json()["interests"] == ["backend", "databases"]
    client.patch("/api/v1/students/me", json={"cgpa": 10}, headers=h)  # unknown field is ignored
    assert client.get("/api/v1/students/me", headers=h).json()["cgpa"] == 8.1


def test_consent_history_and_visibility_matrix(client, world):
    h = world["h"](world["ananya"].user)
    scopes = {c["scope"]: c for c in client.get("/api/v1/students/me/consents", headers=h).json()}
    assert scopes["recruiter_share"]["granted"] is True
    assert client.put("/api/v1/students/me/consents/recruiter_share", json={"granted": False}, headers=h).status_code == 200
    scopes = {c["scope"]: c for c in client.get("/api/v1/students/me/consents", headers=h).json()}
    assert scopes["recruiter_share"]["granted"] is False and scopes["recruiter_share"]["revoked_at"]
    assert client.put("/api/v1/students/me/consents/unknown", json={"granted": True}, headers=h).status_code == 400
    assert any(row["data"].startswith("Support flags") for row in client.get("/api/v1/students/consents/matrix", headers=h).json())


def test_resume_is_generated_from_profile(client, world):
    h = world["h"](world["rahul"].user)
    pdf = client.get("/api/v1/students/me/resume?format=pdf", headers=h)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    html = client.get("/api/v1/students/me/resume?format=html", headers=h).text
    assert "Rahul Kumar" in html and "Python" in html and "Self-reported" in html and "Cloud deployment" in html
