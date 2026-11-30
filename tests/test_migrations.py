"""Alembic migration tests (evidence level: unit tested, real SQLite)."""
import pathlib
import sqlite3

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine

from core.orm import Base

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXPECTED = {"organizations", "users", "audit_logs"}


def _cfg(monkeypatch, db: pathlib.Path) -> Config:
    monkeypatch.setenv("NOC_DB_PATH", str(db))
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    return cfg


def _tables(db):
    con = sqlite3.connect(db)
    try:
        return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        con.close()


def test_upgrade_head_creates_fresh_db_with_tables(tmp_path, monkeypatch):
    db = tmp_path / "fresh" / "noc.db"  # parent does not exist: first install
    command.upgrade(_cfg(monkeypatch, db), "head")
    assert EXPECTED <= _tables(db)


def test_migration_matches_orm_models(tmp_path, monkeypatch):
    db = tmp_path / "noc.db"
    command.upgrade(_cfg(monkeypatch, db), "head")
    engine = create_engine(f"sqlite:///{db}")
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    engine.dispose()
    assert diff == [], f"ORM and migration have drifted: {diff}"


def test_downgrade_base_removes_tables(tmp_path, monkeypatch):
    db = tmp_path / "noc.db"
    cfg = _cfg(monkeypatch, db)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    assert not (EXPECTED & _tables(db))


def test_upgrade_is_idempotent(tmp_path, monkeypatch):
    db = tmp_path / "noc.db"
    cfg = _cfg(monkeypatch, db)
    command.upgrade(cfg, "head")
    command.upgrade(cfg, "head")
    assert EXPECTED <= _tables(db)


def test_0002_preserves_existing_rows_and_downgrades(tmp_path, monkeypatch):
    db = tmp_path / "noc.db"
    cfg = _cfg(monkeypatch, db)
    command.upgrade(cfg, "0001")
    con = sqlite3.connect(db)
    con.execute("INSERT INTO organizations VALUES ('o1','Org',NULL,1,'2026-01-01','2026-01-01')")
    con.execute(
        "INSERT INTO users (id, organization_id, username, password_hash, role, is_active,"
        " failed_login_count, created_at, updated_at)"
        " VALUES ('u1','o1','rajib','h','viewer',1,0,'2026-01-01','2026-01-01')"
    )
    con.commit()
    con.close()
    command.upgrade(cfg, "0002")
    con = sqlite3.connect(db)
    assert con.execute("SELECT username, locked_until FROM users").fetchall() == [("rajib", None)]
    assert "revoked_tokens" in {r[0] for r in con.execute("SELECT name FROM sqlite_master")}
    con.close()
    command.downgrade(cfg, "0001")
    con = sqlite3.connect(db)
    assert con.execute("SELECT username FROM users").fetchall() == [("rajib",)]
    cols = [r[1] for r in con.execute("PRAGMA table_info(users)")]
    assert "locked_until" not in cols
    con.close()
