import pytest

OFFICER_ONLY = [("GET", "/api/v1/students"), ("GET", "/api/v1/analytics/cohort"), ("GET", "/api/v1/audit"), ("GET", "/api/v1/appeals"),
                ("GET", "/api/v1/evidence/pending"), ("GET", "/api/v1/support-flags"), ("GET", "/api/v1/reports/export"),
                ("POST", "/api/v1/fairness/run"), ("GET", "/api/v1/drives/companies")]


def call(client, method, url, headers=None):
    return client.request(method, url, headers=headers, json={} if method == "POST" else None)


@pytest.mark.parametrize("method,url", OFFICER_ONLY)
def test_students_and_recruiters_cannot_use_officer_endpoints(client, world, method, url):
    assert call(client, method, url, world["h"](world["rahul"].user)).status_code == 403
    assert call(client, method, url, world["h"](world["recruiter"])).status_code == 403
    assert call(client, method, url, world["h"](world["univ"])).status_code == 403
    assert call(client, method, url).status_code == 401


def test_officers_cannot_use_student_or_recruiter_endpoints(client, world):
    ho = world["h"](world["officer"])
    for url in ("/api/v1/skills/me", "/api/v1/students/me", "/api/v1/learning/plans/me", "/api/v1/recruiter/roles"):
        assert client.get(url, headers=ho).status_code == 403, url


def test_recruiter_cannot_read_student_data(client, world):
    hr = world["h"](world["recruiter"])
    for url in (f"/api/v1/skills/students/{world['rahul'].id}", f"/api/v1/readiness/students/{world['rahul'].id}?role_id={world['backend_role'].id}",
                "/api/v1/mock-drives/reports"):
        assert client.get(url, headers=hr).status_code == 403, url


def test_only_super_admin_manages_tenants(client, world):
    body = {"name": "New College", "slug": "new-college", "officer_email": "o@new.edu", "officer_name": "O", "officer_password": "Password#1"}
    assert client.post("/api/v1/tenants", json=body, headers=world["h"](world["officer"])).status_code == 403


def test_super_admin_creates_a_college(client, world, db):
    from sqlalchemy import select

    from app.models.user import User

    root = db.scalar(select(User).where(User.email == "root@veriskill.local"))
    body = {"name": "New College", "slug": "new-college", "officer_email": "o@new.edu", "officer_name": "Olive", "officer_password": "Password#1"}
    r = client.post("/api/v1/tenants", json=body, headers=world["h"](root))
    assert r.status_code == 201
    assert client.post("/api/v1/auth/login", json={"email": "o@new.edu", "password": "Password#1"}).json()["role"] == "officer"
    assert client.post("/api/v1/tenants", json=body, headers=world["h"](root)).status_code == 409
    assert client.get("/api/v1/students", headers=world["h"](root)).status_code == 403  # platform admin has no student access


def test_error_responses_use_one_shape(client, world):
    r = client.get("/api/v1/students")
    assert set(r.json()["error"]) == {"code", "message", "details"}
    r = client.post("/api/v1/auth/login", json={"email": "not-an-email"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"
