from enum import StrEnum


class Role(StrEnum):
    STUDENT = "student"
    OFFICER = "officer"
    RECRUITER = "recruiter"
    UNIVERSITY_ADMIN = "university_admin"
    SUPER_ADMIN = "super_admin"


# Permission names are checked by has_perm(); routers mostly use require_roles(), and these
# are used for finer checks and for the visibility matrix shown to students.
ROLE_PERMS: dict[str, set[str]] = {
    Role.STUDENT: {
        "profile:read_own", "profile:write_own", "skills:read_own", "evidence:write_own",
        "assessment:take", "mock:run", "learning:use", "drive:apply", "appeal:create", "consent:manage",
    },
    Role.OFFICER: {
        "student:manage", "skills:manage", "evidence:review", "question_bank:manage", "assessment:manage",
        "mock:manage", "drive:manage", "appeal:decide", "analytics:view", "fairness:view",
        "report:export", "audit:view", "support_flag:review", "application:manage",
    },
    Role.RECRUITER: {"recruiter:search", "candidate:view_shared"},
    Role.UNIVERSITY_ADMIN: {"university:view_aggregate"},
    Role.SUPER_ADMIN: {"tenant:manage"},
}


def has_perm(role: str, perm: str) -> bool:
    return perm in ROLE_PERMS.get(role, set())
