# Veriskill API

FastAPI + PostgreSQL backend for the Veriskill evidence-backed placement platform.

## Quick start (local, SQLite for a fast try-out)
```bash
pip install -e ".[dev]"
python scripts/seed_demo.py --create-tables --students 60
uvicorn app.main:app --reload
# open http://localhost:8000/docs
```
Demo logins (password `Demo@12345`): `officer@meridian.edu`, `rahul.kumar@meridian.edu`, `recruiter@northstar.com`, `admin@university.edu`.

## Production-like (Docker, PostgreSQL + Redis + Celery)
```bash
make up        # runs migrations, applies row-level security, starts api/worker/beat
```

## Tenant isolation (important)
* Every tenant table carries `tenant_id`; every service query filters on it.
* PostgreSQL row-level security (`app/db/rls.sql`) is the second line of defence. It only works when the API connects
  as the **non-superuser** role `veriskill_app` (superusers bypass RLS). Change that role's password before production.
* Run `pytest tests/security` in CI on every commit.

## Design rules enforced in code
* AI output is advisory and logged (`ai_recommendation_logs`); it never changes eligibility, stages, or labels.
* Students are never labelled "at-risk" until an officer confirms a support flag.
* Recruiters only see students who are shared by the college **and** have an active `recruiter_share` consent.
* Recruiter results use neutral ordering (name) unless the recruiter explicitly sorts by matched verified skills.
* Eligibility results store the rule-set version used; appeals override per student with an audit trail.

## Notes
* Machine-test questions are auto-graded from an answer key; real code execution should go through an external judge.
* GitHub integration requests the minimal read-only scope and only reads repository metadata (no code execution).
* Migrations snapshot the current models; use `alembic revision --autogenerate` for later changes.
