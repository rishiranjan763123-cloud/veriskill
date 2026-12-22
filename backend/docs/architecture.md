# Veriskill API: architecture notes

## Layers
`api/v1` routers (thin, role checks, response shaping) -> `services` (business rules, no HTTP) -> `models` (SQLAlchemy) -> PostgreSQL.
`ai/` wraps the model provider behind guardrails and logging. `workers/` runs slow jobs (imports, syncs, nightly expiry, reports).

## Tenant isolation (two lines of defence)
1. Services filter on `tenant_id` and routers compare `resource.tenant_id` with the caller's tenant (404 on mismatch).
2. PostgreSQL row-level security (`app/db/rls.sql`): `app.tenant_id` / `app.bypass_rls` are set per transaction by an
   `after_begin` hook (`core/tenancy.py`), so settings never leak across pooled connections. The API runs as the
   non-superuser role `veriskill_app`; `audit_logs` is append-only for that role.
Bypass is used only for: login/refresh/password reset (no tenant known yet), platform super admin, and the
university aggregate endpoint (which returns suppressed aggregates only).

## Skill state machine
`claimed` (no accepted evidence) -> `verified` (accepted evidence inside validity window) -> `expired` / "Refresh due"
(all accepted evidence past expiry). Platform evidence (assessments, GitHub sync) is auto-accepted; student-supplied
evidence is `pending` until an officer accepts it. A nightly job (`expire_evidence`) recomputes states.

## Decisions that always need a person
Eligibility overrides (appeals), application stage changes, support-flag confirmation, interview scoring, approval of
AI-generated interview questions. AI output is advisory, validated by `ai/guardrails.py` and logged in
`ai_recommendation_logs`.

## Recruiter visibility
A student is visible only if `student_profiles.shared_with_recruiters` (college switch) AND the latest `recruiter_share`
consent is granted. Results are ordered alphabetically unless the recruiter explicitly sorts by matched verified skills;
the basis is always returned in the response. Every candidate detail view is written to the audit log.

## Known limits
* Machine-test questions are graded from an answer key; plug in an external judge (for example Judge0) for code execution.
* Rate limiting is in-process; use Redis for multiple API replicas.
* GitHub evidence relies on metadata heuristics (own commits, non-fork). Treat as strong signal, not proof.
* Interview scoring is by an officer using a 5-criterion rubric; AI does not score students.
