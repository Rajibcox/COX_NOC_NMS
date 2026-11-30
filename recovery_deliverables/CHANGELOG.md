# Changelog — COX NOC/NMS

## [Unreleased] — 2026-11-30
### Fixed (T1.2, `core/config.py`) — 13 new tests in `tests/test_config.py`
- Root detection checked `core/` instead of the project folder and always fell back to the working directory; now resolves from the package location (independent of cwd/drive letter).
- An explicit `PROJECT_ROOT` that does not exist now raises `ProjectRootNotFound` instead of silently using another folder.
- `set_project_root()` now clears cached paths (stale paths after the root moved).
- `.env` parser no longer includes inline comments in values (`1440  # 24 hours` was read literally).
- Database default is now `data/noc.db` (matches `.env.example`, `.gitignore`, docs); `NOC_DB_PATH` overrides.
- `.env` is read from `config/.env`, then `<root>/.env`.
### Added (T1.3)
- `core/orm.py`: SQLAlchemy 2.x models `organizations`, `users`, `audit_logs` (fixed naming convention).
- `core/database.py`: async SQLite engine (WAL, busy_timeout=60000, foreign_keys=ON, synchronous=NORMAL); `StorageUnavailableError` when the database drive is missing (never silently creates a new DB); real `check_database()` probe.
- Alembic (`alembic.ini`, `alembic/env.py`, migration `0001`) using the portable path resolver; DB path override via `NOC_DB_PATH`.
- `tests/` (13 tests): pragmas, storage-missing behaviour, CRUD, constraints, FK enforcement, migration up/down/idempotent, ORM-vs-migration drift check.
### Changed (T1.1)
- Correction: the 0.1.1 entry below claims these dependency changes, but the committed `requirements.txt` still contained `passlib`/`python-jose`/`asyncio-mqtt`. They are actually applied now:
- `requirements.txt`: replaced `passlib` with `pwdlib[argon2]` (passlib breaks on Python 3.13), `python-jose` with `PyJWT[crypto]`; added `aiosqlite`, `cryptography`, `pydantic-settings`; removed unused `asyncio-mqtt`.
### Found during audit
- 0.1.1 entry claimed `tests/test_config.py`, `tests/test_dependencies.py` and a unified `data/noc.db` path; none were in the committed files. `test_config.py` and the `data/noc.db` path now exist (see T1.2 above); `test_dependencies.py` still does not.
### Verification
- Tested on Linux, Python 3.13 only. **NOT VERIFIED — WINDOWS 11 / PYTHON 3.13.3.**

## [0.1.1-phase1-t1.2] - 2026-11-29
### Added
- `.gitignore` excluding `.env`, `.venv`, database files, logs, and caches.
- `MASTER_TASK_QUEUE.md`, `PHASE_0_COMPLETION_REPORT.md`, `T1_1_DEPENDENCY_REPORT.md`, `T1_2_CONFIGURATION_REPORT.md`, `ARCHITECTURE_DECISION_RECORD.md`.
- Automated tests for dependency imports (`tests/test_dependencies.py`) and portable configuration (`tests/test_config.py`).

### Changed
- Reconciled `PROJECT_STATUS.md`, `NEXT_TASK.md`, `KNOWN_ISSUES.md`, and `CHANGELOG.md` to match verified implementation state.
- Updated `requirements.txt` for Python 3.13 compatibility (`pwdlib[argon2]`, `PyJWT[crypto]`, `aiosqlite`, `cryptography`, `pydantic-settings`; removed `passlib`, `python-jose`, `asyncio-mqtt`).
- Repaired `core/config.py` (single authoritative loader, fixed root detection, `./.env` loading, unified `data/noc.db` path, strict separation of Argon2id / JWT HS256 / Fernet keys, secret-safe startup validation).
- Updated `.env.example` with safe placeholder values and separated key variables.

## [0.1.0-audit-baseline] - 2026-11-26
### Initial Audit Baseline
- Preserved original codebase state prior to Phase 1 recovery.
