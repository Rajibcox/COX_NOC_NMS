"""
Authentication service (T1.4).

* Argon2id password hashing via ``pwdlib`` (recommended parameters, transparent rehash).
* JWT access tokens via ``PyJWT`` (HS256, algorithm pinned on decode, required claims).
* Account lockout after repeated failures, with automatic expiry.
* Real logout: token ids (jti) are recorded in ``revoked_tokens``.
* Every login attempt writes an audit row. Passwords, tokens and secrets are never
  logged or stored in audit state.

Callers get one generic ``AuthError`` message for every credential failure, so the
API cannot be used to discover which usernames exist. The precise reason is kept
on ``AuthError.reason`` and in the audit log only.

SQLite returns naive datetimes; ``_aware`` treats them as UTC.
"""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Mapping, Optional

import jwt
from pwdlib import PasswordHash
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.orm import AuditLog, Organization, RevokedToken, User, new_id, utcnow

ROLES = ("platform_admin", "org_admin", "engineer", "viewer")
MIN_PASSWORD_LENGTH = 10
MAX_PASSWORD_LENGTH = 256
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
JWT_ALGORITHM = "HS256"
MIN_JWT_SECRET_LENGTH = 32
_PLACEHOLDER_MARKERS = ("change_this", "changeme", "your_secret", "example")

_hasher = PasswordHash.recommended()
_dummy_hash: Optional[str] = None


class AuthConfigError(RuntimeError):
    """Authentication is not configured safely (message never contains secrets)."""


class AuthError(Exception):
    """Credential or token failure. ``str(error)`` is always generic."""

    def __init__(self, reason: str, message: str = "Invalid credentials"):
        super().__init__(message)
        self.reason = reason  # for audit/logging only; never show to the client


class PasswordPolicyError(ValueError):
    pass


# ─── Settings ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class AuthSettings:
    jwt_secret: str
    access_token_minutes: int = 60

    def __repr__(self) -> str:  # keep the secret out of logs and tracebacks
        return f"AuthSettings(access_token_minutes={self.access_token_minutes}, jwt_secret=***)"


def load_auth_settings(env: Optional[Mapping[str, str]] = None) -> AuthSettings:
    env = os.environ if env is None else env
    secret = env.get("JWT_SECRET_KEY", "")
    if len(secret) < MIN_JWT_SECRET_LENGTH:
        raise AuthConfigError(
            f"JWT_SECRET_KEY must be set and at least {MIN_JWT_SECRET_LENGTH} characters long"
        )
    if any(marker in secret.lower() for marker in _PLACEHOLDER_MARKERS):
        raise AuthConfigError("JWT_SECRET_KEY still contains a placeholder value")
    raw = env.get("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    try:
        minutes = int(str(raw).strip())
    except ValueError as exc:
        raise AuthConfigError("ACCESS_TOKEN_EXPIRE_MINUTES must be an integer") from exc
    if not 1 <= minutes <= 1440:
        raise AuthConfigError("ACCESS_TOKEN_EXPIRE_MINUTES must be between 1 and 1440")
    return AuthSettings(jwt_secret=secret, access_token_minutes=minutes)


# ─── Passwords ────────────────────────────────────────────────────────────

def validate_password(password: str, username: str = "") -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise PasswordPolicyError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise PasswordPolicyError(f"Password must be at most {MAX_PASSWORD_LENGTH} characters")
    if username and password.lower() == username.lower():
        raise PasswordPolicyError("Password must not equal the username")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def _dummy() -> str:
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = _hasher.hash("timing-equalisation-only")
    return _dummy_hash


def _verify(password: str, stored_hash: str) -> tuple[bool, Optional[str]]:
    try:
        return _hasher.verify_and_update(password, stored_hash)
    except Exception:  # malformed stored hash counts as a failure, never a crash
        return False, None


# ─── Helpers ──────────────────────────────────────────────────────────────

def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def normalize_username(username: str) -> str:
    return username.strip().lower()


def _audit(
    session: AsyncSession,
    action: str,
    *,
    user: Optional[User] = None,
    ip: Optional[str] = None,
    state: Optional[dict] = None,
    now: Optional[datetime] = None,
) -> None:
    session.add(
        AuditLog(
            organization_id=user.organization_id if user else None,
            user_id=user.id if user else None,
            action=action,
            entity_type="user",
            entity_id=user.id if user else None,
            after_state=state,
            ip_address=ip,
            created_at=now or utcnow(),
        )
    )


# ─── Tokens ───────────────────────────────────────────────────────────────

def create_access_token(
    user: User, settings: AuthSettings, now: Optional[datetime] = None
) -> tuple[str, str, datetime]:
    now = now or utcnow()
    expires = now + timedelta(minutes=settings.access_token_minutes)
    jti = uuid.uuid4().hex
    payload = {
        "sub": user.id,
        "org": user.organization_id,
        "role": user.role,
        "jti": jti,
        "typ": "access",
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM), jti, expires


def decode_token(token: str, settings: AuthSettings) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[JWT_ALGORITHM],  # pinned: rejects alg=none and algorithm confusion
            options={"require": ["exp", "iat", "sub", "jti"]},
        )
    except jwt.PyJWTError as exc:
        raise AuthError("invalid_token", "Invalid token") from exc
    if payload.get("typ") != "access":
        raise AuthError("wrong_token_type", "Invalid token")
    return payload


# ─── Users ────────────────────────────────────────────────────────────────

async def create_user(
    session: AsyncSession,
    *,
    username: str,
    password: str,
    role: str = "viewer",
    organization_id: Optional[str] = None,
    email: Optional[str] = None,
    actor: Optional[User] = None,
) -> User:
    username = normalize_username(username)
    if not username:
        raise ValueError("username is required")
    if role not in ROLES:
        raise ValueError(f"role must be one of {ROLES}")
    if role == "platform_admin" and organization_id is not None:
        raise ValueError("platform_admin must not belong to an organization")
    if role != "platform_admin" and organization_id is None:
        raise ValueError("organization_id is required for non-platform roles")
    validate_password(password, username)
    user = User(
        id=new_id(),
        organization_id=organization_id,
        username=username,
        email=email,
        password_hash=hash_password(password),
        role=role,
    )
    session.add(user)
    await session.flush()
    session.add(
        AuditLog(
            organization_id=organization_id,
            user_id=actor.id if actor else None,
            action="user.create",
            entity_type="user",
            entity_id=user.id,
            after_state={"username": username, "role": role},
        )
    )
    await session.commit()
    return user


# ─── Login / logout ───────────────────────────────────────────────────────

@dataclass(frozen=True)
class LoginResult:
    access_token: str
    expires_at: datetime
    user: User


async def authenticate(
    session: AsyncSession,
    settings: AuthSettings,
    username: str,
    password: str,
    *,
    ip: Optional[str] = None,
    now: Optional[datetime] = None,
) -> LoginResult:
    """Verify credentials. Commits its own audit rows, including on failure."""
    now = now or utcnow()
    uname = normalize_username(username)[:100]
    user = (await session.execute(select(User).where(User.username == uname))).scalar_one_or_none()

    async def fail(reason: str, target: Optional[User] = None) -> None:
        _audit(
            session, "auth.login.failure", user=target, ip=ip,
            state={"username": uname[:64], "reason": reason}, now=now,
        )
        await session.commit()
        raise AuthError(reason)

    if user is None:
        _verify(password, _dummy())  # same cost as a real check
        await fail("unknown_user")

    org_active = True
    if user.organization_id is not None:
        org = await session.get(Organization, user.organization_id)
        org_active = bool(org and org.is_active)

    locked_until = _aware(user.locked_until)
    if locked_until is not None and locked_until > now:
        _verify(password, _dummy())
        await fail("account_locked", user)

    if not user.is_active or not org_active:
        _verify(password, _dummy())
        await fail("account_disabled", user)

    valid, new_hash = _verify(password, user.password_hash)
    if not valid:
        await session.execute(
            update(User).where(User.id == user.id)
            .values(failed_login_count=User.failed_login_count + 1)
        )
        await session.refresh(user)
        reason = "bad_password"
        if user.failed_login_count >= MAX_FAILED_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
            user.failed_login_count = 0
            reason = "bad_password_account_locked"
        await fail(reason, user)

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now
    if new_hash:
        user.password_hash = new_hash  # parameters were upgraded
    token, _jti, expires = create_access_token(user, settings, now)
    _audit(session, "auth.login.success", user=user, ip=ip, now=now)
    await session.commit()
    return LoginResult(access_token=token, expires_at=expires, user=user)


async def verify_token(
    session: AsyncSession,
    settings: AuthSettings,
    token: str,
    *,
    now: Optional[datetime] = None,
) -> User:
    """Return the user for a valid, unrevoked token; otherwise raise ``AuthError``."""
    payload = decode_token(token, settings)
    if await session.get(RevokedToken, payload["jti"]) is not None:
        raise AuthError("token_revoked", "Invalid token")
    user = await session.get(User, payload["sub"])
    if user is None or not user.is_active:
        raise AuthError("user_unavailable", "Invalid token")
    if user.organization_id is not None:
        org = await session.get(Organization, user.organization_id)
        if org is None or not org.is_active:
            raise AuthError("organization_unavailable", "Invalid token")
    return user


async def logout(
    session: AsyncSession,
    settings: AuthSettings,
    token: str,
    *,
    ip: Optional[str] = None,
) -> None:
    """Revoke the token. Idempotent; an invalid token raises ``AuthError``."""
    payload = decode_token(token, settings)
    if await session.get(RevokedToken, payload["jti"]) is None:
        session.add(
            RevokedToken(
                jti=payload["jti"],
                user_id=payload["sub"],
                expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
            )
        )
        user = await session.get(User, payload["sub"])
        _audit(session, "auth.logout", user=user, ip=ip)
        await session.commit()


async def purge_expired_revocations(
    session: AsyncSession, now: Optional[datetime] = None
) -> int:
    now = now or utcnow()
    result = await session.execute(delete(RevokedToken).where(RevokedToken.expires_at < now))
    await session.commit()
    return result.rowcount or 0
