# Architecture Recovery Plan — COX NOC/NMS

## 1. Recovery Strategy

Preserve the working domain models, adapter interfaces, and engine business logic, while rebuilding the **missing Phase 1 runtime spine** in controlled, testable increments. Do **not** rewrite the entire codebase from scratch; instead, establish a clean baseline, fix foundational defects first, and wire each domain module onto real SQLite/SQLAlchemy persistence and authenticated FastAPI endpoints phase by phase.

---

## 2. Baseline & Branching Plan

1. **Preserve Original Baseline:** Copy the current `/Users/rajibdey/Documents/COX_NOC_NMS` state to a read-only baseline archive/folder (or initialize Git and tag `v0.1.0-audit-baseline` before any edits).
2. **Development Copy:** Perform all recovery work on a separate working branch/copy so the original baseline remains untouched.

---

## 3. Component Disposition

| Disposition | Modules / Files | Action Required |
|---|---|---|
| **Reuse (As-Is or Minor Cleanup)** | `app/models/asset.py`, `capability_profile.py`, `customer.py`, `engineer.py`, `hierarchy.py`, `monitoring/adapters/base.py`, `monitoring/adapters/mikrotik/*`, `monitoring/adapters/olt/profile.py`, `huawei.py`, `monitoring/adapters/switch/profile.py`, `cisco.py`, `discovery/*`, `topology/*`, `incidents/engine.py`, `helpdesk/engine.py`, `analytics/engine.py`, `ai/engine.py` | Keep domain enums, dataclasses, and business rules; replace in-memory dicts with SQLAlchemy repositories as each phase is wired. |
| **Repair** | `core/config.py`, `core/logging.py`, `core/middleware.py`, `main.py`, `scripts/start_noc.py`, `requirements.txt`, `monitoring/adapters/snmp.py`, `icmp.py`, `polling_worker.py`, `notifications/engine.py`, `change_management/engine.py`, `app/models/change_request.py`, `web/templates/*.html`, `BACKUP_NOC.bat` | Fix path/env resolution, CORS, `uvicorn.run`, async I/O blocking, broken `approve_change`, `test_channel`, and Python 3.13 deps. |
| **Replace** | `passlib` -> `pwdlib[argon2]`, `python-jose` -> `PyJWT`, `monitoring/adapters/olt/vsol.py` placeholder OIDs | Replace broken/deprecated packages; mark VSOL OIDs `UNKNOWN` until MIBs are supplied. |
| **Newly Develop** | `core/database.py`, `alembic/` migrations, `app/models/user.py`, `app/models/audit_log.py`, `app/models/monitoring_policy.py`, `security/crypto.py`, `security/auth.py`, `core/process_lock.py`, `api/v1/*`, `schemas/*`, remaining web pages, `tests/*`, missing OLT/Switch adapters | Build the missing persistence, auth, API, UI, locking, and test layers. |

---

## 4. Target Modular Monolith Architecture

```
START_NOC.bat / Windows Task Scheduler
  └── scripts/start_noc.py (acquires PID/file lock, validates portable paths & SSD health)
        ├── FastAPI + Uvicorn (main.py)
        │     ├── core/config.py (portable root, ./.env, data/noc.db)
        │     ├── core/database.py (SQLAlchemy 2.x async + aiosqlite WAL + busy_timeout=60000)
        │     ├── core/middleware.py (JWT auth + strict organization_id tenant isolation + RBAC)
        │     ├── api/v1/* (versioned REST endpoints + Pydantic v2 schemas)
        │     └── web/ (Jinja2 + HTMX/Tailwind or lightweight JS dashboard, zero build step)
        └── Background Supervisor (asyncio tasks in same process for 8 GB RAM)
              ├── PollingWorker (ICMP, SNMP, RouterOS, OLT, Switch)
              ├── SSD Health Monitor (pauses DB writes on disconnect, resumes on reconnect)
              └── Notification & Scheduler Workers
```

---

## 5. Safest Implementation Order

1. **Baseline & Reconcile Docs** (preserve baseline, correct `PROJECT_STATUS.md`, `COMPATIBILITY_MATRIX.md`, `NEXT_TASK.md`).
2. **Phase 1 (Foundation):** Fix `requirements.txt` (Python 3.13), `core/config.py`, `core/logging.py`, build `core/database.py` + Alembic initial schema, build `User` + Argon2id/JWT auth + `TenantIsolationMiddleware` + real `/health` + single-instance lock + wire `main.py` & `start_noc.py` + write Phase 1 `pytest` suite.
3. **Phase 2–3 (Asset Core & Monitoring Engine):** Persist `Organization`, `Hierarchy`, `Asset`, `Credential` (Fernet-encrypted), `MonitoringPolicy`; fix async ICMP/SNMP & wire `PollingWorker` into `start_noc.py` lifespan.
4. **Phase 4–6 (Vendors & Customer Visibility):** Wire MikroTik, OLT, Switch adapters & Customer correlation; separate code tests from hardware validation.
5. **Phase 7–13 (Operations, UI, Hardening):** Wire Discovery, Topology, Incidents, Engineers/Change Management (with persistent kill switch & fixed two-person approval), Notifications, Helpdesk, Analytics, Optional AI, and full 29-page Web UI + Windows portable hardening.
