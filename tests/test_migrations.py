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
