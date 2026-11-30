# Next Task — Phase 1: T1.5 Tenant isolation and RBAC

**Last Updated:** 2026-11-30

## Done
- T1.1 dependencies, T1.2 portable config (13 tests), T1.3 database + Alembic, T1.4 authentication (27 tests). 53 tests pass on Linux/Python 3.13. Windows NOT VERIFIED.

## Next (one task)
- **T1.5:** a permission model (roles -> permissions) and a FastAPI dependency `require_permission(...)` built on `get_current_user`. Tenant isolation enforced in the data layer (every org-scoped query filtered by the caller's organization; platform_admin cross-org access audited). Review the existing draft `core/middleware.py` first and keep what works. Tests: cross-tenant read/write returns 403/404, role matrix, platform_admin audit.

## After that
- T1.6 process lock + real `/health` (use `core.database.check_database`), T1.7 startup wiring (`main.py`, remove `allow_origins=["*"]` with credentials), T1.8 login/dashboard pages, T1.9 integration/security tests.
