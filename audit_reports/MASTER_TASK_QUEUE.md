# Master Task Queue — COX NOC/NMS

**Current Phase:** Phase 0 (Project Audit & Recovery) — Audit Complete, Awaiting Owner Approval  
**Immediate Next Task:** `T0.1` — Create preserved baseline & reconcile contradictory status docs, followed by `T1.1` (Phase 1 Foundation).

---

## Phase 0 — Audit & Baseline
- [x] **T0.0** Complete codebase audit and produce 10 audit reports (`audit_reports/*`).
- [ ] **T0.1** Create preserved read-only baseline copy / Git tag `v0.1.0-audit-baseline` *(requires approval)*.
- [ ] **T0.2** Reconcile `PROJECT_STATUS.md`, `NEXT_TASK.md`, `TASK_QUEUE.md`, and `COMPATIBILITY_MATRIX.md` to reflect verified state.

## Phase 1 — Foundation (Next Approved Phase)
- [ ] **T1.1** Update `requirements.txt` for Python 3.13 compatibility (`pwdlib[argon2]`, `PyJWT[crypto]`, `aiosqlite`, `cryptography`, `pydantic-settings`; remove `passlib`, `asyncio-mqtt`).
- [ ] **T1.2** Fix `core/config.py` (root detection from `core/..`, load `./.env`, unify DB path to `data/noc.db`, fix `.env` `SECRET_KEY`/`ALGORITHM`) and clean duplicate definitions in `core/logging.py`.
- [ ] **T1.3** Implement `core/database.py` (SQLAlchemy 2.x async engine, SQLite WAL + `busy_timeout=60000`, session dependency) and initialize Alembic (`alembic.ini`, `alembic/env.py`, initial migration).
- [ ] **T1.4** Implement `User` model, `security/auth.py` (Argon2id + JWT access/refresh), and `api/v1/auth.py` (`/api/auth/login`, `/logout`, `/me`).
- [ ] **T1.5** Rewrite `core/middleware.py` (`TenantIsolationMiddleware` + `get_current_user` + `require_permission` + `prevent_cross_tenant_access`).
- [ ] **T1.6** Implement `core/process_lock.py` (single-instance PID/file lock) and real `/health` endpoint in `main.py`.
- [ ] **T1.7** Wire `scripts/start_noc.py` and `main.py` lifespan to actually launch FastAPI/Uvicorn and background services cleanly.
- [ ] **T1.8** Fix and serve `web/templates/login.html` and `dashboard.html` via FastAPI routes.
- [ ] **T1.9** Write Phase 1 `pytest` suite in `tests/` (config, logging, Alembic migration, auth, tenant isolation, `/health` integration) and verify 100% pass.

## Phase 2–13 Backlog (Summary)
- **Phase 2:** Organization, Hierarchy, Asset, CapabilityProfile, MonitoringPolicy, Fernet Credential Encryption (`security/crypto.py`), API + UI.
- **Phase 3:** Async ICMP/SNMP, Metric DB storage, `PollingWorker` orchestration, SSD disconnect/reconnect recovery.
- **Phase 4–5:** MikroTik, OLT (Huawei, VSOL, BDCOM, DBC, C-DATA, ECOM, Generic), Switch (Cisco, Huawei, D-Link, Ruijie, TP-Link, MikroTik, Generic) adapters.
- **Phase 6–8:** Customer correlation & Wi-Fi, Discovery & Topology, Incident correlation & root-cause hypotheses.
- **Phase 9–11:** Engineer & Change Management (fix two-person approval & persistent kill switch), Notifications & Helpdesk, Analytics & Reports.
- **Phase 12–13:** Optional AI module, full 29-page Web UI, Windows 11 portable deployment hardening & backup/restore verification.
