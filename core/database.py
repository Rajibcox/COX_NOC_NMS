"""
Database infrastructure (T1.3): SQLAlchemy 2.x async engine for SQLite.

* Path comes from the portable resolver in ``core.config`` (never a hardcoded
  drive letter) unless an explicit path is supplied.
* Every connection gets WAL, busy_timeout, foreign_keys and synchronous=NORMAL.
* If the storage location is missing (e.g. external SSD disconnected) we raise
  ``StorageUnavailableError`` instead of silently creating a new empty database
  somewhere else. First-time creation must be explicit (``create_dir=True``).
"""

from __future__ import annotations

import pathlib
from typing import AsyncIterator, Optional

from sqlalchemy import event, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

BUSY_TIMEOUT_MS = 60000


class StorageUnavailableError(RuntimeError):
    """The directory that should hold the database is missing or not writable."""


def default_db_path() -> pathlib.Path:
    from core.config import get_db_path

    return get_db_path()


def sqlite_url(db_path: pathlib.Path, *, async_driver: bool = True) -> str:
    driver = "sqlite+aiosqlite" if async_driver else "sqlite"
    return f"{driver}:///{pathlib.Path(db_path).resolve().as_posix()}"


def ensure_storage(db_path: pathlib.Path, *, create_dir: bool = False) -> None:
    parent = pathlib.Path(db_path).resolve().parent
    if not parent.is_dir():
        if not create_dir:
            raise StorageUnavailableError(
                f"Database directory does not exist: {parent}. "
                "Is the external drive connected? "
                "(Use create_dir=True only for first-time setup.)"
            )
        try:
            parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StorageUnavailableError(f"Cannot create {parent}: {exc}") from exc
    probe = parent / ".db_write_probe"
    try:
        probe.write_text("")
        probe.unlink(missing_ok=True)
    except OSError as exc:
        raise StorageUnavailableError(f"Database directory not writable: {parent}: {exc}") from exc


def _apply_sqlite_pragmas(dbapi_connection, _record) -> None:
    cur = dbapi_connection.cursor()
    try:
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA synchronous=NORMAL")
    finally:
        cur.close()


def create_db_engine(
    db_path: Optional[pathlib.Path] = None, *, create_dir: bool = False, echo: bool = False
) -> AsyncEngine:
    path = pathlib.Path(db_path) if db_path is not None else default_db_path()
    ensure_storage(path, create_dir=create_dir)
    engine = create_async_engine(sqlite_url(path), echo=echo)
    sync_engine: Engine = engine.sync_engine
    event.listen(sync_engine, "connect", _apply_sqlite_pragmas)
    return engine


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


async def session_scope(
    factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """FastAPI-style dependency generator: commit on success, rollback on error."""
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def check_database(engine: AsyncEngine) -> dict:
    """Real health probe for /health. Never reports 'ok' without querying."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            journal = (await conn.execute(text("PRAGMA journal_mode"))).scalar()
            integrity = (await conn.execute(text("PRAGMA quick_check"))).scalar()
        return {
            "status": "ok" if integrity == "ok" else "degraded",
            "journal_mode": journal,
            "integrity": integrity,
        }
    except Exception as exc:  # report the failure; do not mask it
        return {"status": "unavailable", "error": type(exc).__name__}
