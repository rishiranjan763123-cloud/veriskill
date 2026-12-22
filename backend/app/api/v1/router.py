from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    appeals,
    applications,
    assessments,
    audit,
    auth,
    drives,
    eligibility,
    evidence,
    fairness,
    integrations_github,
    learning,
    mock_drives,
    readiness,
    recruiter,
    reports,
    skills,
    students,
    support_flags,
    tenants,
)

api_router = APIRouter()
for module in (auth, tenants, students, skills, evidence, integrations_github, assessments, mock_drives, readiness, learning,
               drives, eligibility, appeals, applications, recruiter, analytics, fairness, reports, support_flags, audit):
    api_router.include_router(module.router)
