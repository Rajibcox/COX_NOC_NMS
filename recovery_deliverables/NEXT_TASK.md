# Next Task — Phase 1: T1.4 Authentication

**Last Updated:** 2026-11-30

## Done
- T1.1 dependencies, T1.3 database + Alembic (13 tests passing on Linux/Python 3.13; Windows NOT VERIFIED).
- T1.2 portable config is UNVERIFIED: write `tests/test_config.py` (root detection, drive-letter independence, missing-storage behaviour) and reconcile the DB path (`database/noc.db` vs documented `data/noc.db`) before relying on it.

## Next (one task)
- **T1.4 — Authentication:** password hashing with `pwdlib[argon2]` (Argon2id), JWT with `PyJWT`, login/logout service on top of `core/orm.py` `User`, failed-login counter and lockout, audit-log entries for login success/failure. No secrets in logs. Tests included.

## After that
- T1.5 tenant isolation + RBAC, T1.6 process lock + real `/health` (use `core.database.check_database`), T1.7 startup, T1.8 login/dashboard pages, T1.9 integration/security tests.
