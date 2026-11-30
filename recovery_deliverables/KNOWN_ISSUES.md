# Known Issues — COX NOC/NMS

**Last Updated:** 2026-11-29

## Resolved in T1.1–T1.2
- **[RESOLVED] `.env` Path Mismatch:** `core/config.py` previously searched `config/.env` instead of project root `./.env`, and `resolve_project_root()` checked `core/` instead of root. Fixed in `T1.2`.
- **[RESOLVED] Database Path Mismatch:** `core/config.py` previously pointed to `database/noc.db` while `.env` and `.bat` scripts pointed to `data/noc.db`. Unified to `data/noc.db` in `T1.2`.
- **[RESOLVED] Python 3.13 Incompatible Dependencies:** Replaced `passlib[argon2]` with `pwdlib[argon2]` and `python-jose` with `PyJWT[crypto]` in `T1.1`.
- **[RESOLVED] Confused Crypto Config in `.env.example`:** Separated `PASSWORD_HASH_ALGORITHM` (`argon2id`), `JWT_ALGORITHM` (`HS256`), `JWT_SECRET_KEY`, and `CREDENTIAL_ENCRYPTION_KEY` (Fernet).

## Active / Open Issues (Tracked for Upcoming Phases)
1. **No Database Engine or Migrations Yet (Phase 1 — T1.3):** `database/` is empty; all models/engines currently use in-memory dicts.
2. **No Authentication or Tenant Isolation Middleware Yet (Phase 1 — T1.4/T1.5):** `core/middleware.py` is still a stub and `main.py` `/health` returns hardcoded values.
3. **Startup Script Does Not Launch Services (Phase 1 — T1.7):** `scripts/start_noc.py` has web server and monitoring startup commented out.
4. **Blocking I/O in SNMP/ICMP Adapters (Phase 3):** `monitoring/adapters/snmp.py` and `icmp.py` use blocking sockets/sleep/subprocess inside `async def`.
5. **No Physical Hardware Validation:** All vendor adapters (MikroTik, OLTs, Switches) lack physical device testing; `vsol.py` uses `XXXXX` placeholder OIDs.
6. **Change Management Bugs (Phase 9):** `approve_change` passes `cr.requested_by_id` instead of `approver_id`; kill switch is non-persistent.
7. **Notification & Analytics Bugs (Phases 10–11):** `test_channel` calls `asyncio.run()` inside async context; `AnalyticsEngine` calls missing `IncidentEngine.get_incidents_in_period()`.
8. **Windows `BACKUP_NOC.bat` `wmic` Deprecation (Phase 13):** `wmic` is deprecated/removed in newer Windows 11 builds.
