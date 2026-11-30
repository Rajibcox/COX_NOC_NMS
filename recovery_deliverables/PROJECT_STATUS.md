# Project Status — COX NOC/NMS

**Last Updated:** 2026-11-30  
**Current Phase:** Phase 1 — Foundation (T1.1–T1.4 done; T1.5 next)  
**Overall Status:** RECOVERY IN PROGRESS (Not Production-Ready)

---

## Phase Summary (Verified Against Source & Tests)

| Phase | Name | Verified Status | Notes |
|---|---|---|---|
| **0** | Project Audit & Baseline Preservation | **COMPLETE** | Audit completed; baseline preserved (`v0.1.0-audit-baseline`); docs reconciled. |
| **1** | Project Foundation | **IN PROGRESS (T1.1–T1.4 done)** | Deps fixed for Py3.13; portable config fixed; DB + Alembic (2 migrations); authentication service + API (Argon2id, JWT, lockout, revocation, audit). 53 unit tests pass (Linux/Py3.13). `T1.5` (tenant isolation + RBAC) next. Windows NOT VERIFIED. Not yet wired into `main.py`. |
| **2** | Generic Asset Core | **PRESENT BUT DISCONNECTED** | In-memory models exist (`app/models/*`); DB persistence, Fernet crypto, and APIs missing. |
| **3** | Communication & Monitoring Engine | **PARTIALLY IMPLEMENTED** | `PollingWorker` & `MetricStorage` disconnected; SNMP/ICMP use blocking I/O and hardcoded community. |
| **4** | MikroTik Adapter | **BLOCKED BY HARDWARE VALIDATION** | Code drafted (`monitoring/adapters/mikrotik/*`); unwired and untested against hardware. |
| **5** | OLT & Switch Adapters | **PARTIALLY IMPLEMENTED** | `vsol.py` has placeholder OIDs; BDCOM/DBC/C-DATA/ECOM and several switches missing. |
| **6** | Customer Visibility | **PRESENT BUT DISCONNECTED** | In-memory correlation logic; `wifi_monitor.py` has placeholder. |
| **7** | Discovery & Topology | **PRESENT BUT DISCONNECTED** | In-memory scanner/approval/topology; no DB or API. |
| **8** | Incident Intelligence | **PRESENT BUT DISCONNECTED** | In-memory engine; missing `get_incidents_in_period` method. |
| **9** | Engineer & Change Management | **PARTIALLY IMPLEMENTED** | In-memory; `approve_change` bug and non-persistent kill switch. |
| **10** | Notifications & Helpdesk | **PARTIALLY IMPLEMENTED** | `test_channel` `asyncio.run()` bug; browser delivery placeholder; Helpdesk in-memory. |
| **11** | Analytics & Reports | **PRESENT BUT DISCONNECTED** | In-memory; depends on DB metrics and missing `IncidentEngine` method. |
| **12** | Optional AI Intelligence | **PRESENT BUT DISCONNECTED** | Disabled by default; unwired. |
| **13** | Production Hardening & Deployment | **NOT STARTED** | Pending completion of Phases 1–12. |
