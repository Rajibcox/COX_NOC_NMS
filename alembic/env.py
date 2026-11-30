"""Alembic environment — portable SQLite path, no hardcoded drive letters."""
import os
import pathlib

from alembic import context
from sqlalchemy import create_engine, event

from core.database import _apply_sqlite_pragmas, ensure_storage, sqlite_url
from core.orm import Base

config = context.config
target_metadata = Base.metadata


def _resolve_db_path() -> pathlib.Path:
    x = context.get_x_argument(as_dictionary=True)
    if x.get("db_path"):
        return pathlib.Path(x["db_path"])
    if os.environ.get("NOC_DB_PATH"):
        return pathlib.Path(os.environ["NOC_DB_PATH"])
    from core.config import get_db_path

    return get_db_path()


def run_migrations_offline() -> None:
    url = sqlite_url(_resolve_db_path(), async_driver=False)
    context.configure(
        url=url, target_metadata=target_metadata, literal_binds=True, render_as_batch=True
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    path = _resolve_db_path()
    ensure_storage(path, create_dir=True)  # migrations may create the DB on first install
    engine = create_engine(sqlite_url(path, async_driver=False))
    event.listen(engine, "connect", _apply_sqlite_pragmas)
    with engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata, render_as_batch=True
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
