# Changelog — COX NOC/NMS

## [Unreleased] — 2026-11-30
### Added (T1.3)
- `core/orm.py`: SQLAlchemy 2.x models `organizations`, `users`, `audit_logs` (fixed naming convention).
- `core/database.py`: async SQLite engine (WAL, busy_timeout=60000, foreign_keys=ON, synchronous=NORMAL); `StorageUnavailableError` when the database drive is missing (never silently creates a new DB); real `check_database()` probe.
- Alembic (`alembic.ini`, `alembic/env.py`, migration `0001`) using the portable path resolver; DB path override via `NOC_DB_PATH`.
- `tests/` (13 tests): pragmas, storage-missing behaviour, CRUD, constraints, FK enforcement, migration up/down/idempotent, ORM-vs-migration drift check.
### Changed (T1.1)
- Correction: the 0.1.1 entry below claims these dependency changes, but the committed `requirements.txt` still contained `passlib`/`python-jose`/`asyncio-mqtt`. They are actually applied now:
- `requirements.txt`: replaced `passlib` with `pwdlib[argon2]` (passlib breaks on Python 3.13), `python-jose` with `PyJWT[crypto]`; added `aiosqlite`, `cryptography`, `pydantic-settings`; removed unused `asyncio-mqtt`.
### Found during audit
- 0.1.1 entry claims `tests/test_config.py`, `tests/test_dependencies.py` and a unified `data/noc.db` path; none of these were present in the committed files. T1.2 is therefore unverified.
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
