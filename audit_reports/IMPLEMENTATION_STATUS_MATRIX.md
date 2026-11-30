# Implementation Status Matrix — COX NOC/NMS

**Classification Legend:**
- `IMPLEMENTED AND VERIFIED`: Code complete, wired into runtime, and verified by passing automated tests.
- `IMPLEMENTED BUT NOT TESTED`: Code complete and wired, but lacks automated test verification.
- `PARTIALLY IMPLEMENTED`: Meaningful code exists, but key logic, persistence, or wiring is incomplete/broken.
- `PRESENT BUT DISCONNECTED`: Module/class exists in isolation (often in-memory), not wired into `main.py`, DB, or startup.
- `PLACEHOLDER / SIMULATION ONLY`: Stubs, hardcoded responses, or placeholder OIDs/values.
- `MISSING`: Not present in the codebase.
- `BLOCKED BY HARDWARE VALIDATION`: Code/profile exists or is drafted, but requires physical vendor hardware/MIBs for validation.
- `UNKNOWN`: Insufficient evidence to determine status.

---

| Domain / Feature | Classification | Evidence (Files / Modules / Tests) | Notes |
|---|---|---|---|
| **Startup & Orchestration** (`START_NOC.bat`, `scripts/start_noc.py`, `main.py`) | `PARTIALLY IMPLEMENTED` | `scripts/start_noc.py` L65–72; `main.py`; `logs/noc.log` | `start_noc.py` comments out `_start_monitoring()` and `_start_web_server()`. `main.py` has all routers commented out. |
| **Portable Config & `.env` Loader** (`core/config.py`, `.env`) | `PARTIALLY IMPLEMENTED` | `core/config.py` L22–28, L118–133; `.env` | Searches `config/.env` instead of `./.env`; `resolve_project_root()` checks `core/` instead of root; `db_path` mismatch (`database/noc.db` vs `data/noc.db`); `.env` has unevaluated `$(python3 ...)` string for `SECRET_KEY`. |
| **Structured Logging** (`core/logging.py`) | `IMPLEMENTED BUT NOT TESTED` | `core/logging.py`; `logs/noc.log` | Produces JSON & console logs, but has duplicate function definitions and deprecated `datetime.utcnow()`. |
| **Database & Alembic Migrations** | `MISSING` | `database/` (empty); `DATABASE_DESIGN.md` | No SQLAlchemy engine/session, no `alembic.ini`, no migrations. All models use in-memory dicts. |
| **Authentication (Argon2id, JWT, Sessions)** | `MISSING` | `security/` (empty); `core/middleware.py` L18–31 | No `User` model, no password hashing, no JWT issue/verify, no login/logout endpoints. |
| **Tenant Isolation & RBAC** (`core/middleware.py`) | `PLACEHOLDER / SIMULATION ONLY` | `core/middleware.py` L35–107 | `TenantIsolationMiddleware.app` is `pass`; `get_organization_filter` hardcodes `platform_super_admin`. |
| **Health Endpoint** (`main.py` `/health`) | `PLACEHOLDER / SIMULATION ONLY` | `main.py` L47–57 | Returns hardcoded `"healthy"`, `"ok"`, `0` workers without checking storage, DB, or workers. |
| **Organization & Hierarchy Models** | `PRESENT BUT DISCONNECTED` | `core/models/organization.py`; `app/models/hierarchy.py` | Pure-Python in-memory CRUD only; no SQLAlchemy table or API endpoints. |
| **Generic Asset, Capability & Policy Models** | `PRESENT BUT DISCONNECTED` | `app/models/asset.py`, `capability_profile.py` | In-memory CRUD; `monitoring_policies` model is missing. |
| **Credential Encryption** (`app/models/credential.py`) | `PARTIALLY IMPLEMENTED` | `app/models/credential.py` L114; `credentials/` (empty) | Model exists, but Fernet encryption/decryption service is missing (`"<decrypted at service layer>"` placeholder). |
| **Generic ICMP & SNMP Adapters** | `PARTIALLY IMPLEMENTED` | `monitoring/adapters/icmp.py`, `snmp.py` | Raw UDP SNMP hardcodes `"public"` community, v2c only, blocks event loop (`socket`/`time.sleep`), no SNMPv1/v3. |
| **Polling Worker & Metric Storage** | `PRESENT BUT DISCONNECTED` | `monitoring/workers/polling_worker.py`, `metrics/storage.py` | Not started by `start_noc.py` or `main.py`. Worker only instantiates `ICMPAdapter`/`SNMPAdapter` (not MikroTik/OLT/Switch). Metrics stored in memory only. |
| **MikroTik RouterOS API & SNMP Adapters** | `BLOCKED BY HARDWARE VALIDATION` | `monitoring/adapters/mikrotik/api_adapter.py`, `snmp_adapter.py`, `base.py` | Code exists, not wired into `PollingWorker`, uses `ssl.CERT_NONE`, 0 tests, no physical MikroTik hardware tested (`KNOWN_ISSUES.md` #6). |
| **Huawei OLT Adapter** | `BLOCKED BY HARDWARE VALIDATION` | `monitoring/adapters/olt/huawei.py`, `profile.py` | Enterprise OIDs drafted, single-OID `get` only (no SNMP table walk), untested against hardware/MIBs. |
| **VSOL OLT Adapter** | `PLACEHOLDER / SIMULATION ONLY` | `monitoring/adapters/olt/vsol.py` L19–57 | Uses `1.3.6.1.4.1.XXXXX.*` placeholder OIDs. |
| **BDCOM, DBC, C-DATA, ECOM OLT Adapters** | `MISSING` | `monitoring/adapters/olt/` | Listed in `COMPATIBILITY_MATRIX.md`, no code files exist. |
| **Cisco & Generic Switch Adapters** | `BLOCKED BY HARDWARE VALIDATION` | `monitoring/adapters/switch/cisco.py`, `generic_switch.py` | Code exists, not wired into `PollingWorker`, untested against hardware. |
| **Huawei, D-Link, Ruijie, TP-Link, MikroTik Switch Adapters** | `MISSING` | `monitoring/adapters/switch/` | Listed in `COMPATIBILITY_MATRIX.md`, no dedicated adapter files exist. |
| **Customer Correlation & Wi-Fi Monitor** | `PRESENT BUT DISCONNECTED` | `monitoring/customer/correlation.py`, `wifi_monitor.py`; `app/models/customer.py` | In-memory correlation logic; `wifi_monitor.py` `collect_client_stats` returns `None` placeholder. |
| **Discovery & Topology** | `PRESENT BUT DISCONNECTED` | `discovery/scanner.py`, `approval.py`; `topology/manager.py`, `probes.py` | In-memory classes only; no API routes, no UI, no DB persistence. |
| **Incident Intelligence Engine** | `PRESENT BUT DISCONNECTED` | `incidents/engine.py` | Deduplication, correlation, maintenance suppression in memory; missing `get_incidents_in_period` method expected by `analytics/engine.py`. |
| **Engineer & Change Management** | `PARTIALLY IMPLEMENTED` | `change_management/engine.py`; `app/models/engineer.py`, `change_request.py` | In-memory; `approve_change` passes `cr.requested_by_id` instead of `approver_id`; `two_person_approver_id` set to `"approved"` string placeholder; kill switch is non-persistent global bool. |
| **Notifications Engine** | `PARTIALLY IMPLEMENTED` | `notifications/engine.py` | `test_channel` uses `asyncio.run()` (crashes in async loop); `send_notification` drops `subject`/`incident_id`; `_deliver_browser` is a placeholder. |
| **Helpdesk CSV/Excel Import** | `PRESENT BUT DISCONNECTED` | `helpdesk/engine.py` | In-memory CSV/Excel parsing and customer matching; no API/UI/DB persistence. |
| **Analytics & Reporting** | `PRESENT BUT DISCONNECTED` | `analytics/engine.py` | In-memory; calls non-existent `get_incidents_in_period` on `IncidentEngine`; `fpdf` not in `requirements.txt`. |
| **Optional AI Module** | `PRESENT BUT DISCONNECTED` | `ai/engine.py` | Provider framework (OpenAI/Anthropic/Ollama) disabled by default; no API/UI integration. |
| **REST API (`api/v1/*`) & Schemas** | `MISSING` | `api/` (empty), `schemas/` (empty) | 0 API endpoints implemented (except hardcoded `/health`). |
| **Web Dashboard (29 planned pages)** | `PARTIALLY IMPLEMENTED` | `web/templates/login.html`, `dashboard.html` | Only 2 static HTML templates exist (with minor HTML/CSS bugs); not served by FastAPI; 27+ pages missing. |
| **Windows Portable Deployment & Locking** | `PARTIALLY IMPLEMENTED` | `*.bat`, `scripts/*.ps1` | No single-instance PID/DB lock; no SSD disconnect/reconnect recovery loop; `BACKUP_NOC.bat` uses deprecated `wmic`. |
| **Automated Test Suite** | `MISSING` | `tests/` (empty) | 0 unit, integration, security, or migration tests. |
