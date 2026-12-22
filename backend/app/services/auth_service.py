import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import Forbidden, Unauthorized
from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_reset_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.core.tenancy import bind_tenant
from app.integrations.email_provider import send_email
from app.models.user import User
from app.services import audit_service
from app.utils.dates import utcnow


def _issue(user: User) -> dict:
    return {
        "access_token": create_access_token(user.id, user.role, user.tenant_id),
        "refresh_token": create_refresh_token(user.id),
        "token_type": "bearer",
        "role": user.role,
        "tenant_id": user.tenant_id,
    }


def _find_by_email(db: Session, email: str) -> User | None:
    bind_tenant(db, None, bypass=True)  # login has no tenant yet
    return db.scalar(select(User).where(func.lower(User.email) == email.lower()))


def login(db: Session, email: str, password: str, ip: str | None = None) -> dict:
    user = _find_by_email(db, email)
    if not user or user.status == "disabled" or not verify_password(password, user.password_hash):
        raise Unauthorized("Invalid email or password")
    if user.status == "invited":
        raise Forbidden("Account not activated yet. Use the invitation link to set a password.")
    user.last_login_at = utcnow()
    audit_service.log(db, actor=user, action="auth.login", entity_type="user", entity_id=user.id, ip=ip)
    db.commit()
    return _issue(user)


def refresh(db: Session, refresh_token: str) -> dict:
    claims = decode_token(refresh_token, "refresh")
    bind_tenant(db, None, bypass=True)
    user = db.get(User, uuid.UUID(claims["sub"]))
    if not user or user.status != "active":
        raise Unauthorized("Account is not active")
    return _issue(user)


def start_password_reset(db: Session, email: str) -> None:
    """Always returns quietly so the endpoint cannot be used to discover accounts."""
    user = _find_by_email(db, email)
    if not user or user.status == "disabled":
        return
    link = f"{get_settings().frontend_url}/reset-password?token={create_reset_token(user.id)}"
    send_email(user.email, "Set or reset your Veriskill password", f'<p>Use this link within 30 minutes: <a href="{link}">{link}</a></p>')


def complete_password_reset(db: Session, token: str, new_password: str, ip: str | None = None) -> None:
    claims = decode_token(token, "reset")
    bind_tenant(db, None, bypass=True)
    user = db.get(User, uuid.UUID(claims["sub"]))
    if not user or user.status == "disabled":
        raise Unauthorized("Invalid reset link")
    user.password_hash = hash_password(new_password)
    if user.status == "invited":
        user.status = "active"
    audit_service.log(db, actor=user, action="auth.password_reset", entity_type="user", entity_id=user.id, ip=ip)
    db.commit()
