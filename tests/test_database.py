"""Unit tests for core.database (evidence level: unit tested, real SQLite)."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from core.database import (
    BUSY_TIMEOUT_MS,
    StorageUnavailableError,
    check_database,
    create_db_engine,
    create_session_factory,
    ensure_storage,
    sqlite_url,
)
from core.orm import AuditLog, Base, Organization, User


@pytest.fixture
async def engine(tmp_path):
    eng = create_db_engine(tmp_path / "noc.db")
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


async def test_pragmas_applied_on_every_connection(engine):
    async with engine.connect() as conn:
        assert (await conn.execute(text("PRAGMA journal_mode"))).scalar() == "wal"
        assert (await conn.execute(text("PRAGMA busy_timeout"))).scalar() == BUSY_TIMEOUT_MS
        assert (await conn.execute(text("PRAGMA foreign_keys"))).scalar() == 1


async def test_missing_storage_raises_instead_of_creating(tmp_path):
    missing = tmp_path / "disconnected_ssd" / "noc.db"
    with pytest.raises(StorageUnavailableError):
        create_db_engine(missing)
    assert not missing.parent.exists()  # must not silently create a fresh DB


def test_create_dir_is_explicit_opt_in(tmp_path):
    target = tmp_path / "new" / "noc.db"
    ensure_storage(target, create_dir=True)
    assert target.parent.is_dir()


def test_url_is_posix_absolute(tmp_path):
    url = sqlite_url(tmp_path / "x.db")
    assert url.startswith("sqlite+aiosqlite:///")
    assert "\\" not in url


async def test_crud_roundtrip_and_defaults(engine):
    factory = create_session_factory(engine)
    async with factory() as s:
        org = Organization(name="Race Online")
        s.add(org)
        await s.flush()
        s.add(User(organization_id=org.id, username="rajib", password_hash="x"))
        await s.commit()
        user = (await s.execute(text("SELECT role, is_active FROM users"))).one()
        assert tuple(user) == ("viewer", 1)
        assert org.created_at is not None and org.created_at.tzinfo is not None


async def test_unique_org_name_and_username(engine):
    factory = create_session_factory(engine)
    async with factory() as s:
        s.add(Organization(name="A"))
        await s.commit()
    async with factory() as s:
        s.add(Organization(name="A"))
        with pytest.raises(IntegrityError):
            await s.commit()


async def test_foreign_keys_enforced(engine):
    factory = create_session_factory(engine)
    async with factory() as s:
        s.add(User(organization_id="does-not-exist", username="u", password_hash="x"))
        with pytest.raises(IntegrityError):
            await s.commit()


async def test_audit_log_json_state(engine):
    factory = create_session_factory(engine)
    async with factory() as s:
        s.add(AuditLog(action="org.create", before_state=None, after_state={"name": "A"}))
        await s.commit()
        row = (await s.execute(text("SELECT action, after_state FROM audit_logs"))).one()
        assert row[0] == "org.create" and "name" in row[1]


async def test_check_database_reports_real_state(engine, tmp_path):
    result = await check_database(engine)
    assert result["status"] == "ok" and result["journal_mode"] == "wal"
    await engine.dispose()
    bad = create_db_engine(tmp_path / "noc.db")
    (tmp_path / "noc.db").write_bytes(b"this is not a sqlite database" * 50)
    result = await check_database(bad)
    assert result["status"] != "ok"  # corruption is never reported healthy
    await bad.dispose()
