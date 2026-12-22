from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select

from app.api.deps import AnyUser, DbSession, client_ip
from app.core.rate_limit import RateLimiter
from app.models.student import StudentProfile
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MeResponse,
    RefreshRequest,
    ResetPasswordRequest,
    TokenPair,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])
login_limit = RateLimiter(10, 60, "login")
reset_limit = RateLimiter(5, 300, "reset")


@router.post("/login", response_model=TokenPair, dependencies=[Depends(login_limit)])
def login(body: LoginRequest, request: Request, db: DbSession):
    return auth_service.login(db, body.email, body.password, client_ip(request))


@router.post("/refresh", response_model=TokenPair)
def refresh(body: RefreshRequest, db: DbSession):
    return auth_service.refresh(db, body.refresh_token)


@router.post("/forgot-password", status_code=202, dependencies=[Depends(reset_limit)])
def forgot_password(body: ForgotPasswordRequest, db: DbSession):
    auth_service.start_password_reset(db, body.email)
    return {"message": "If that email is registered, a reset link has been sent."}


@router.post("/reset-password", status_code=204)
def reset_password(body: ResetPasswordRequest, request: Request, db: DbSession):
    auth_service.complete_password_reset(db, body.token, body.new_password, client_ip(request))
    return Response(status_code=204)


@router.post("/logout", status_code=204)
def logout(user: AnyUser):
    """Tokens are stateless and short-lived; the client discards them. Hook for a token deny-list if needed."""
    return Response(status_code=204)


@router.get("/me", response_model=MeResponse)
def me(user: AnyUser, db: DbSession):
    student = db.scalar(select(StudentProfile.id).where(StudentProfile.user_id == user.id)) if user.role == "student" else None
    return {"user": user, "student_id": student}
