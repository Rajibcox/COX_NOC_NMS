# Missing Features Report — COX NOC/NMS

This report lists all features required by the Master Project Directive (Parts 4–12) that are currently **missing**, **empty scaffolds**, or **non-functional stubs**.

---

## 1. Foundational Infrastructure (Phase 1)
1. **Database Engine & Session Management (`core/database.py`):** No SQLAlchemy 2.x async engine (`sqlite+aiosqlite://`), no `WAL` mode / `busy_timeout=60000` setup, no single-writer coordination, no PostgreSQL migration configuration.
2. **Alembic Migrations (`alembic.ini`, `alembic/`):** Completely absent. None of the 23 tables in `DATABASE_DESIGN.md` are created in any database.
3. **Authentication & User Model:** No `User` SQLAlchemy model, no Argon2id password hashing, no JWT access/refresh token issuance or validation, no `/api/auth/login` or `/api/auth/logout` endpoints, no login rate-limiting or account lockout, no CSRF protection.
4. **Working Tenant Isolation & RBAC Enforcement:** `core/middleware.py` is a non-functional stub; no DB-level `organization_id` scoping or endpoint authorization dependencies exist.
5. **Real `/health` Endpoint:** Currently returns static JSON; must probe storage writability, SQLite connectivity, active org count, and `PollingWorker` status.
6. **Single-Instance Process Locking & SSD Disconnect Recovery:** No PID/lockfile mechanism to prevent two PCs or two processes from corrupting the SQLite DB on the portable SSD; no pause/resume loop on SSD disconnect/reconnect.

---

## 2. API & Web Application (Part 6)
7. **REST API Layer (`api/v1/*`, `schemas/*`):** Both directories are completely empty. All 11 planned routers (`organizations`, `devices`, `incidents`, `notifications`, `helpdesk`, `analytics`, `engineers`, `changes`, `discovery`, `topology`, `ai`, plus `auth` and `dashboard`) are missing.
8. **Web Dashboard Pages (27 of 29 pages missing):** Only `login.html` and `dashboard.html` exist as unserved static HTML files. Missing: Platform overview (wired), Organization management, Regions & sites, Network & rack inventory, Device inventory, Device details, Live monitoring, MikroTik monitoring, OLT monitoring, Switch monitoring, Customer/session monitoring, Topology, Discovery, Incidents, Notifications, Engineers, Duty roster, Tasks, Maintenance, Change requests & approvals, Helpdesk imports, Analytics & reports, Adapter/plugin management, Organization config, User & role management, Audit history, System settings, System health.

---

## 3. Core Asset, Security & Monitoring Gaps (Phases 2–6)
9. **Credential Encryption Service:** `credentials/` is empty and `app/models/credential.py` has no Fernet/KMS encryption or decryption implementation.
10. **Monitoring Policy Model:** Referenced by `Asset.monitoring_policy_id`, but no `monitoring_policy.py` model exists.
11. **SNMPv1 / SNMPv3 & Table Walk Support:** `monitoring/adapters/snmp.py` only sends raw UDP SNMPv2c single-OID GETs with hardcoded `"public"` community; lacks SNMPv1, SNMPv3 (authPriv), and SNMP WALK/GETNEXT for interface/PON/ONU tables.
12. **PollingWorker Adapter Dispatch:** `PollingWorker._create_adapter` does not support `routeros_api`, `mikrotik_snmp`, `huawei_olt`, `vsol_olt`, `cisco_switch`, or `generic_olt`/`generic_switch`.
13. **Missing OLT Adapters:** BDCOM, DBC, C-DATA, and ECOM OLT adapters (`monitoring/adapters/olt/`) are missing; VSOL OLT has only placeholder OIDs (`1.3.6.1.4.1.XXXXX.*`).
14. **Missing Switch Adapters:** Huawei, D-Link, Ruijie, TP-Link, and dedicated MikroTik switch adapters (`monitoring/adapters/switch/`) are missing.
15. **Missing Protocol Adapters:** SSH/CLI, generic REST API, NETCONF, Syslog receiver, and Webhook receiver adapters are missing.
16. **Wi-Fi Client Stats Collection:** `WifiRouterMonitor.collect_client_stats()` returns `None` placeholder.

---

## 4. Operations, Testing & Deployment Gaps (Phases 7–13)
17. **Persistent Audit Log:** No append-only `audit_logs` table or service capturing before/after state, IP, user-agent, and correlation ID.
18. **Persistent Kill Switch & Network Operation Executors:** `ChangeManagementEngine` kill switch is an in-memory Python boolean; no actual device-side execution hooks (e.g., RouterOS interface disable / PPPoE disconnect) with pre/post state capture exist.
19. **Automated Test Suite (`tests/`):** 0 unit, integration, migration, auth, tenant-isolation, or adapter mock tests exist.
20. **Dependency & Python 3.13 Alignment:** `requirements.txt` lacks `aiosqlite` and `cryptography`, comments out `pysnmp-lextudio`, and includes Python 3.13-incompatible `passlib[argon2]` and unused `asyncio-mqtt`.
