# Changelog — COX NOC/NMS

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
