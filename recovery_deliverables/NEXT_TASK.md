# Next Task — Phase 1: T1.3 Database & Migrations (Awaiting Approval)

**Last Updated:** 2026-11-29

## Completed in Current Authorization
- **Phase 0 (`T0.1`–`T0.4`):** Immutable baseline preserved, Git-tracked working copy initialized (`v0.1.0-audit-baseline`), control documents reconciled.
- **Phase 1 (`T1.1`–`T1.2`):** Dependencies pinned for Python 3.13 compatibility and portable configuration loader repaired and tested.

## Immediate Next Task (Requires Owner Approval)
- **T1.3 — Database Infrastructure & Alembic Migrations:**
  - Create `core/database.py` (SQLAlchemy 2.x async engine with `aiosqlite`, `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=60000`, `PRAGMA foreign_keys=ON`).
  - Initialize Alembic (`alembic.ini`, `alembic/env.py`) using portable path resolution from `core/config.py`.
  - Create initial schema migration for core foundation tables (`organizations`, `users`, `audit_logs`) and verify `alembic upgrade head`.
- **T1.4 — Authentication Module:**
  - Implement `User` model, Argon2id password hashing via `pwdlib[argon2]`, and JWT signing/verification via `PyJWT` (`HS256`).
