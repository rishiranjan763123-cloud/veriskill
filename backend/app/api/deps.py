import uuid
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Forbidden, NotFound, Unauthorized
from app.core.permissions import Role
from app.core.security import decode_token
from app.core.tenancy import bind_tenant
from app.db.session import get_db
from app.models.student import StudentProfile
from app.models.user import User

bearer = HTTPBearer(auto_error=False)
DbSession = Annotated[Session, Depends(get_db)]


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def get_current_user(db: DbSession, creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> User:
    if not creds:
        raise Unauthorized("Missing credentials")
    claims = decode_token(creds.credentials, "access")
    tid = claims.get("tid")
    bind_tenant(db, tid, bypass=tid is None)  # tenant-less roles need a bypass just to read their own user row
    user = db.get(User, uuid.UUID(claims["sub"]))
    if not user or user.status != "active":
        raise Unauthorized("Account is not active")
    if (str(user.tenant_id) if user.tenant_id else None) != tid:
        raise Unauthorized("Token does not match the account")
    if user.role != Role.SUPER_ADMIN:
        bind_tenant(db, user.tenant_id, bypass=False)  # drop the bypass for everything after authentication
    return user


def require_roles(*roles: Role):
    allowed = {r.value for r in roles}

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise Forbidden("Your role cannot access this resource")
        return user

    return dependency


def get_current_student(db: DbSession, user: User = Depends(require_roles(Role.STUDENT))) -> StudentProfile:
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if not profile:
        raise NotFound("Student profile not found")
    return profile


def aggregate_db(db: DbSession, user: User = Depends(require_roles(Role.UNIVERSITY_ADMIN))) -> Session:
    """University admins only ever read aggregates, computed with an explicit bypass inside this dependency."""
    bind_tenant(db, None, bypass=True)
    return db


OfficerUser = Annotated[User, Depends(require_roles(Role.OFFICER))]
StudentUser = Annotated[StudentProfile, Depends(get_current_student)]
RecruiterUser = Annotated[User, Depends(require_roles(Role.RECRUITER))]
AnyUser = Annotated[User, Depends(get_current_user)]
