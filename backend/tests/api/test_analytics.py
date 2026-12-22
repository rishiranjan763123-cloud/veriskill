def test_cohort_dashboard_numbers_and_definitions(client, world):
    ho = world["h"](world["officer"])
    r = client.get("/api/v1/analytics/cohort", headers=ho)
    assert r.status_code == 200
    k = r.json()["kpis"]
    assert k["students"] == 40 and 0 < k["opted_in"] <= 40
    assert 0 <= k["verified_skill_coverage_pct"] <= 100 and k["placed"] <= k["opted_in"]
    assert k["placement_rate_pct"] == round(100 * k["placed"] / k["opted_in"], 1)
    assert "offers_this_month" in r.json()["definitions"]
    assert r.json()["skill_gaps"] and all(0 <= g["gap_pct"] <= 100 for g in r.json()["skill_gaps"])
    assert client.get("/api/v1/analytics/heatmap", headers=ho).json()["rows"]


def test_reports_export_as_xlsx_and_pdf(client, world):
    ho = world["h"](world["officer"])
    x = client.get("/api/v1/reports/export?type=students&format=xlsx", headers=ho)
    assert x.status_code == 200 and x.content[:2] == b"PK"
    p = client.get("/api/v1/reports/export?type=cohort&format=pdf", headers=ho)
    assert p.status_code == 200 and p.content.startswith(b"%PDF")
    assert client.get("/api/v1/reports/export?type=cohort&format=html", headers=ho).text.count("<table") >= 3


def test_fairness_flags_prompt_investigation_not_conclusions(client, world, db):
    from sqlalchemy import delete, select

    from app.models.application import Application
    from app.models.student import StudentProfile

    ho = world["h"](world["officer"])
    db.execute(delete(Application))  # start from a clean slate (the demo seed already placed some students)
    students = list(db.scalars(select(StudentProfile).where(StudentProfile.tenant_id == world["meridian"].id)))
    for i, s in enumerate(students[:24]):
        s.gender = "Male" if i < 12 else "Female"
        db.add(Application(tenant_id=s.tenant_id, drive_id=world["drive"].id, student_id=s.id,
                           stage=("offered" if i < 9 or 12 <= i < 14 else "applied")))
    db.commit()
    res = client.post("/api/v1/fairness/run", json={}, headers=ho).json()
    gender = {r["group_label"]: r for r in res if r["dimension"] == "gender"}
    assert gender["Male"]["selection_rate"] == 0.75 and gender["Female"]["flagged"] is True
    assert gender["Female"]["ratio_to_best"] < 0.8
    assert "not proof of bias" in client.get("/api/v1/fairness", headers=ho).json()["limitations"]


def test_university_view_is_aggregate_only_and_suppresses_small_groups(client, world):
    hu = world["h"](world["univ"])
    r = client.get("/api/v1/analytics/university", headers=hu)
    assert r.status_code == 200
    colleges = {c["college"]: c for c in r.json()["colleges"]}
    assert colleges["Coastal College"]["suppressed"] is True  # only 1 student
    assert colleges["Meridian Institute"]["suppressed"] is False
    assert "roll_no" not in str(r.json()) and "email" not in str(r.json())
