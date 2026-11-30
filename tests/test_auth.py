"""Authentication tests (evidence level: unit tested; real SQLite, real Argon2id, real JWT)."""
import json
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from core import auth
from core.auth import AuthError, AuthSettings
from core.auth_api import build_auth_router
from core.database import create_db_engine, create_session_factory
from core.orm import AuditLog, Base, Organization, RevokedToken, User

SECRET = "x" * 40
GOOD = "correct horse battery"


@pytest.fixture
def settings():
    return AuthSettings(jwt_secret=SECRET, access_token_minutes=30)


@pytest.fixture
async def factory(tmp_path):
    eng = create_db_engine(tmp_path / "noc.db")
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield create_session_factory(eng)
    await eng.dispose()


@pytest.fixture
async def org_id(factory):
    async with factory() as s:
        org = Organization(name="Race Online")
        s.add(org)
        await s.commit()
        return org.id


@pytest.fixture
async def user_id(factory, org_id):
    async with factory() as s:
        u = await auth.create_user(
            s, username="Rajib", password=GOOD, role="org_admin", organization_id=org_id
        )
        return u.id


async def _audit_actions(factory):
    async with factory() as s:
        rows = (await s.execute(select(AuditLog).order_by(AuditLog.id))).scalars().all()
        return [r.action for r in rows], rows


# ── passwords ─────────────────────────────────────────────────────────────

def test_hash_is_argon2id_and_not_plaintext():
    h = auth.hash_password(GOOD)
    assert h.startswith("$argon2id$") and GOOD not in h
    assert auth.hash_password(GOOD) != h  # salted


def test_password_policy():
    with pytest.raises(auth.PasswordPolicyError):
        auth.validate_password("short")
    with pytest.raises(auth.PasswordPolicyError):
        auth.validate_password("a" * 300)
    with pytest.raises(auth.PasswordPolicyError):
        auth.validate_password("RajibRajib", "rajibrajib")
    auth.validate_password(GOOD, "rajib")


def test_malformed_stored_hash_is_a_failure_not_a_crash():
    assert auth._verify("whatever", "not-a-hash")[0] is False


# ── settings ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "env",
    [
        {},
        {"JWT_SECRET_KEY": "short"},
        {"JWT_SECRET_KEY": "CHANGE_THIS_" + "a" * 40},
        {"JWT_SECRET_KEY": SECRET, "ACCESS_TOKEN_EXPIRE_MINUTES": "0"},
        {"JWT_SECRET_KEY": SECRET, "ACCESS_TOKEN_EXPIRE_MINUTES": "99999"},
        {"JWT_SECRET_KEY": SECRET, "ACCESS_TOKEN_EXPIRE_MINUTES": "abc"},
    ],
)
def test_unsafe_settings_rejected_without_leaking_secret(env):
    with pytest.raises(auth.AuthConfigError) as err:
        auth.load_auth_settings(env)
    assert SECRET not in str(err.value)


def test_settings_ok_and_repr_hides_secret():
    s = auth.load_auth_settings({"JWT_SECRET_KEY": SECRET, "ACCESS_TOKEN_EXPIRE_MINUTES": "45"})
    assert s.access_token_minutes == 45 and SECRET not in repr(s)


# ── tokens ────────────────────────────────────────────────────────────────

def _fake_user():
    return User(id="u1", organization_id="o1", username="x", password_hash="h", role="viewer")


def test_token_roundtrip(settings):
    token, jti, exp = auth.create_access_token(_fake_user(), settings)
    p = auth.decode_token(token, settings)
    assert p["sub"] == "u1" and p["jti"] == jti and p["typ"] == "access" and p["role"] == "viewer"


def test_tampered_wrong_secret_none_alg_and_expired_tokens_rejected(settings):
    token, _, _ = auth.create_access_token(_fake_user(), settings)
    with pytest.raises(AuthError):
        auth.decode_token(token[:-3] + ("AAA" if token[-3:] != "AAA" else "BBB"), settings)
    with pytest.raises(AuthError):
        auth.decode_token(token, AuthSettings(jwt_secret="y" * 40))
    unsigned = jwt.encode({"sub": "u1", "jti": "j", "iat": 1, "exp": 4102444800, "typ": "access"},
                          key=None, algorithm="none")
    with pytest.raises(AuthError):
        auth.decode_token(unsigned, settings)
    old = datetime.now(timezone.utc) - timedelta(hours=2)
    expired, _, _ = auth.create_access_token(_fake_user(), settings, now=old)
    with pytest.raises(AuthError):
        auth.decode_token(expired, settings)


def test_wrong_token_type_rejected(settings):
    now = datetime.now(timezone.utc)
    t = jwt.encode({"sub": "u", "jti": "j", "iat": now, "exp": now + timedelta(minutes=5),
                    "typ": "refresh"}, SECRET, algorithm="HS256")
    with pytest.raises(AuthError):
        auth.decode_token(t, settings)


# ── create_user ───────────────────────────────────────────────────────────

async def test_create_user_rules(factory, org_id):
    async with factory() as s:
        with pytest.raises(ValueError):
            await auth.create_user(s, username="a", password=GOOD, role="god", organization_id=org_id)
        with pytest.raises(ValueError):
            await auth.create_user(s, username="a", password=GOOD, role="viewer")
        with pytest.raises(ValueError):
            await auth.create_user(s, username="a", password=GOOD, role="platform_admin",
                                   organization_id=org_id)
        admin = await auth.create_user(s, username="Root", password=GOOD, role="platform_admin")
        assert admin.username == "root" and admin.organization_id is None


# ── login ─────────────────────────────────────────────────────────────────

async def test_login_success_audits_and_resets_counters(factory, settings, user_id):
    async with factory() as s:
        r = await auth.authenticate(s, settings, " RAJIB ", GOOD, ip="10.0.0.5")
        assert r.user.last_login_at is not None and r.user.failed_login_count == 0
    actions, rows = await _audit_actions(factory)
    assert "auth.login.success" in actions
    blob = json.dumps([(x.after_state, x.ip_address) for x in rows], default=str)
    assert GOOD not in blob and r.access_token not in blob


async def test_wrong_password_and_unknown_user_look_identical(factory, settings, user_id):
    async with factory() as s:
        with pytest.raises(AuthError) as bad:
            await auth.authenticate(s, settings, "rajib", "wrong-password-123")
        with pytest.raises(AuthError) as unknown:
            await auth.authenticate(s, settings, "nobody", "wrong-password-123")
    assert str(bad.value) == str(unknown.value) == "Invalid credentials"
    assert bad.value.reason == "bad_password" and unknown.value.reason == "unknown_user"
    actions, _ = await _audit_actions(factory)
    assert actions.count("auth.login.failure") == 2


async def test_lockout_after_repeated_failures_then_expires(factory, settings, user_id):
    t0 = datetime.now(timezone.utc)
    async with factory() as s:
        for _ in range(auth.MAX_FAILED_ATTEMPTS):
            with pytest.raises(AuthError):
                await auth.authenticate(s, settings, "rajib", "nope-nope-nope", now=t0)
    async with factory() as s:
        with pytest.raises(AuthError) as locked:  # even the right password is refused
            await auth.authenticate(s, settings, "rajib", GOOD, now=t0 + timedelta(minutes=1))
        assert locked.value.reason == "account_locked"
        later = t0 + timedelta(minutes=auth.LOCKOUT_MINUTES + 1)
        ok = await auth.authenticate(s, settings, "rajib", GOOD, now=later)
        assert ok.user.locked_until is None and ok.user.failed_login_count == 0


async def test_successful_login_resets_failure_counter(factory, settings, user_id):
    async with factory() as s:
        for _ in range(auth.MAX_FAILED_ATTEMPTS - 1):
            with pytest.raises(AuthError):
                await auth.authenticate(s, settings, "rajib", "nope-nope-nope")
        await auth.authenticate(s, settings, "rajib", GOOD)
        for _ in range(auth.MAX_FAILED_ATTEMPTS - 1):  # would lock if the counter had not reset
            with pytest.raises(AuthError):
                await auth.authenticate(s, settings, "rajib", "nope-nope-nope")
        assert (await auth.authenticate(s, settings, "rajib", GOOD)).user.id == user_id


async def test_disabled_user_and_inactive_org_rejected(factory, settings, user_id, org_id):
    async with factory() as s:
        u = await s.get(User, user_id)
        u.is_active = False
        await s.commit()
        with pytest.raises(AuthError) as e:
            await auth.authenticate(s, settings, "rajib", GOOD)
        assert e.value.reason == "account_disabled"
        u.is_active = True
        (await s.get(Organization, org_id)).is_active = False
        await s.commit()
        with pytest.raises(AuthError):
            await auth.authenticate(s, settings, "rajib", GOOD)


async def test_login_upgrades_hash_when_parameters_change(factory, settings, org_id):
    from pwdlib import PasswordHash
    from pwdlib.hashers.argon2 import Argon2Hasher

    weak = PasswordHash((Argon2Hasher(time_cost=1, memory_cost=1024, parallelism=1),)).hash(GOOD)
    async with factory() as s:
        u = await auth.create_user(s, username="old", password=GOOD, role="viewer",
                                   organization_id=org_id)
        u.password_hash = weak
        await s.commit()
        await auth.authenticate(s, settings, "old", GOOD)
        assert (await s.get(User, u.id)).password_hash != weak


# ── token verification and logout ─────────────────────────────────────────

async def test_verify_then_logout_revokes_token(factory, settings, user_id):
    async with factory() as s:
        token = (await auth.authenticate(s, settings, "rajib", GOOD)).access_token
        assert (await auth.verify_token(s, settings, token)).id == user_id
        await auth.logout(s, settings, token)
        await auth.logout(s, settings, token)  # idempotent
        with pytest.raises(AuthError) as e:
            await auth.verify_token(s, settings, token)
        assert e.value.reason == "token_revoked"
        assert len((await s.execute(select(RevokedToken))).scalars().all()) == 1


async def test_token_of_disabled_user_stops_working(factory, settings, user_id):
    async with factory() as s:
        token = (await auth.authenticate(s, settings, "rajib", GOOD)).access_token
        (await s.get(User, user_id)).is_active = False
        await s.commit()
        with pytest.raises(AuthError):
            await auth.verify_token(s, settings, token)


async def test_purge_expired_revocations(factory, settings, user_id):
    async with factory() as s:
        s.add(RevokedToken(jti="old", user_id=user_id,
                           expires_at=datetime.now(timezone.utc) - timedelta(days=1)))
        s.add(RevokedToken(jti="new", user_id=user_id,
                           expires_at=datetime.now(timezone.utc) + timedelta(days=1)))
        await s.commit()
        assert await auth.purge_expired_revocations(s) == 1
        left = (await s.execute(select(RevokedToken.jti))).scalars().all()
        assert left == ["new"]


# ── HTTP API ──────────────────────────────────────────────────────────────

@pytest.fixture
async def client(factory, settings, user_id):
    app = FastAPI()
    router, _ = build_auth_router(factory, settings)
    app.include_router(router)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def test_api_login_me_logout_flow(client):
    r = await client.post("/auth/login", json={"username": "rajib", "password": GOOD})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer" and GOOD not in r.text
    hdr = {"Authorization": f"Bearer {body['access_token']}"}
    me = await client.get("/auth/me", headers=hdr)
    assert me.status_code == 200 and me.json()["username"] == "rajib"
    assert "password" not in me.text
    assert (await client.post("/auth/logout", headers=hdr)).status_code == 204
    assert (await client.get("/auth/me", headers=hdr)).status_code == 401


async def test_api_rejects_bad_credentials_and_missing_or_garbage_tokens(client):
    r = await client.post("/auth/login", json={"username": "rajib", "password": "wrong-password-1"})
    assert r.status_code == 401 and r.json()["detail"] == "Invalid credentials"
    assert r.headers["www-authenticate"] == "Bearer"
    assert (await client.get("/auth/me")).status_code == 401
    bad = await client.get("/auth/me", headers={"Authorization": "Bearer not.a.token"})
    assert bad.status_code == 401
    assert (await client.post("/auth/logout")).status_code == 401


async def test_api_validates_input_sizes(client):
    r = await client.post("/auth/login", json={"username": "rajib", "password": "p" * 5000})
    assert r.status_code == 422
    r = await client.post("/auth/login", json={"username": "", "password": "x"})
    assert r.status_code == 422
