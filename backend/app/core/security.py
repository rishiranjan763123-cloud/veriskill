import base64
import hashlib
import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings
from app.core.errors import Unauthorized


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=get_settings().bcrypt_rounds)).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def _make_token(sub: str, token_type: str, ttl: timedelta, extra: dict | None = None) -> str:
    now = datetime.now(UTC)
    payload = {"sub": sub, "typ": token_type, "iat": now, "exp": now + ttl, "jti": uuid.uuid4().hex}
    payload.update(extra or {})
    return jwt.encode(payload, get_settings().secret_key, algorithm="HS256")


def create_access_token(user_id, role: str, tenant_id) -> str:
    s = get_settings()
    return _make_token(
        str(user_id), "access", timedelta(minutes=s.access_token_minutes),
        {"role": role, "tid": str(tenant_id) if tenant_id else None},
    )


def create_refresh_token(user_id) -> str:
    return _make_token(str(user_id), "refresh", timedelta(days=get_settings().refresh_token_days))


def create_reset_token(user_id) -> str:
    return _make_token(str(user_id), "reset", timedelta(minutes=get_settings().reset_token_minutes))


def create_state_token(student_id) -> str:
    """Short-lived signed state for OAuth round trips."""
    return _make_token(str(student_id), "oauth_state", timedelta(minutes=10))


def decode_token(token: str, expected_type: str) -> dict:
    try:
        claims = jwt.decode(token, get_settings().secret_key, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise Unauthorized("Token expired")
    except jwt.PyJWTError:
        raise Unauthorized("Invalid token")
    if claims.get("typ") != expected_type:
        raise Unauthorized("Invalid token type")
    return claims


def _fernet() -> Fernet:
    s = get_settings()
    key = s.fernet_key or base64.urlsafe_b64encode(hashlib.sha256(s.secret_key.encode()).digest()).decode()
    return Fernet(key.encode())


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt_secret(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken:
        raise Unauthorized("Stored credential could not be decrypted")
