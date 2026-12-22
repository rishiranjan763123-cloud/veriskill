import secrets
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import Role
from app.core.security import create_reset_token, hash_password
from app.integrations.email_provider import render_email, send_email
from app.models.student import StudentProfile
from app.models.user import User
from app.services import audit_service


def _parse_row(row: dict) -> dict:
    email = row.get("email", "").lower()
    if "@" not in email:
        raise ValueError("invalid email")
    if not row.get("roll_no"):
        raise ValueError("roll_no is required")
    try:
        batch = int(row["batch"])
    except (KeyError, ValueError):
        raise ValueError("batch must be a year, e.g. 2026")
    cgpa = None
    if row.get("cgpa"):
        cgpa = float(row["cgpa"])
        if not 0 <= cgpa <= 10:
            raise ValueError("cgpa must be between 0 and 10")
    backlogs = int(row["backlogs"]) if row.get("backlogs") else 0
    if backlogs < 0:
        raise ValueError("backlogs cannot be negative")
    return {
        "email": email, "full_name": row.get("full_name") or email.split("@")[0], "roll_no": row["roll_no"],
        "branch": row.get("branch", "").strip(), "batch": batch, "program": row.get("program") or "B.Tech",
        "cgpa": cgpa, "backlogs": backlogs, "gender": row.get("gender") or None,
        "category": row.get("category") or None, "phone": row.get("phone") or None,
    }


def create_student(db: Session, tenant_id: uuid.UUID, data: dict, *, invite: bool = True) -> StudentProfile:
    user = User(
        tenant_id=tenant_id, role=Role.STUDENT, email=data["email"], full_name=data["full_name"],
        password_hash=hash_password(secrets.token_urlsafe(24)), status="invited" if invite else "active",
    )
    db.add(user)
    db.flush()
    profile = StudentProfile(
        tenant_id=tenant_id, user_id=user.id, roll_no=data["roll_no"], branch=data["branch"], program=data["program"],
        batch=data["batch"], cgpa=data["cgpa"], backlogs=data["backlogs"], gender=data["gender"],
        category=data["category"], phone=data["phone"],
    )
    db.add(profile)
    db.flush()
    if invite:
        link = f"{get_settings().frontend_url}/reset-password?token={create_reset_token(user.id)}"
        send_email(user.email, "You're invited to Veriskill", render_email("email_invitation.html", name=user.full_name, link=link))
    return profile


def import_roster(db: Session, tenant_id: uuid.UUID, rows: list[dict], actor: User | None, ip: str | None = None) -> dict:
    created = updated = 0
    errors: list[dict] = []
    for i, raw in enumerate(rows, start=2):  # row 1 is the header
        try:
            data = _parse_row(raw)
            with db.begin_nested():
                profile = db.scalar(
                    select(StudentProfile).where(StudentProfile.tenant_id == tenant_id, StudentProfile.roll_no == data["roll_no"])
                )
                if profile:
                    for f in ("branch", "program", "batch", "cgpa", "backlogs", "gender", "category", "phone"):
                        setattr(profile, f, data[f])
                    profile.user.full_name = data["full_name"]
                    updated += 1
                else:
                    if db.scalar(select(func.count()).select_from(User).where(func.lower(User.email) == data["email"])):
                        raise ValueError("email already registered")
                    create_student(db, tenant_id, data)
                    created += 1
        except (ValueError, KeyError) as exc:
            errors.append({"row": i, "error": str(exc)})
    audit_service.log(db, actor=actor, action="students.import", entity_type="student",
                      after={"created": created, "updated": updated, "errors": len(errors)}, ip=ip, tenant_id=tenant_id)
    db.commit()
    return {"created": created, "updated": updated, "errors": errors}
