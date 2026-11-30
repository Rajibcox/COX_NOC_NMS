# Development Roadmap — COX NOC/NMS

This roadmap sequences recovery and feature completion across controlled phases with explicit exit gates.

---

| Phase | Name | Scope & Key Deliverables | Complexity | Dependencies |
|---|---|---|---|---|
| **Phase 0** | Project Audit & Recovery | Inspect archive, verify defects, produce 10 audit reports, preserve baseline, reconcile status docs. | Medium | None |
| **Phase 1** | Foundation | Python 3.13 `requirements.txt`, fixed `core/config.py` & `core/logging.py`, SQLAlchemy 2.x async + SQLite WAL + Alembic migrations, `User` + Argon2id + JWT auth, real `TenantIsolationMiddleware` & RBAC, real `/health`, single-instance lock, wired `start_noc.py` + `main.py`, login + overview UI, Phase 1 `pytest` suite. | High | Phase 0 approval |
| **Phase 2** | Generic Asset Core | Persist Organization, Hierarchy, Asset, CapabilityProfile, MonitoringPolicy, Fernet-encrypted Credential service, CRUD APIs + UI pages, tenant-isolation tests. | Medium | Phase 1 |
| **Phase 3** | Communication & Monitoring Engine | Non-blocking async ICMP & SNMP (v1/v2c/v3 via `pysnmp` or async UDP), Metric DB persistence + retention, `PollingWorker` lifecycle + SSD disconnect pause/resume, live monitoring UI. | High | Phase 2 |
| **Phase 4** | MikroTik Adapter | Wire `RouterOSAPIAdapter` & `MikroTikSNMPAdapter` into `PollingWorker`, configurable TLS verification, PPPoE/DHCP/BGP/OSPF collection, mock tests + lab validation guide. | Medium | Phase 3 |
| **Phase 5** | OLT & Switch Adapters | Table-walk support, Huawei/Generic OLT, clean VSOL placeholder handling, BDCOM/DBC/C-DATA/ECOM profiles, Cisco/Huawei/D-Link/Ruijie/TP-Link/MikroTik switches, MIB upload manager. | High | Phase 3 |
| **Phase 6** | Customer Visibility | Persist `Customer` & `CustomerSession`, wire `CustomerCorrelationEngine` & `WifiRouterMonitor`, office-wise stats, abnormal traffic alerts, customer UI. | Medium | Phases 4 & 5 |
| **Phase 7** | Discovery & Topology | Persist discovery jobs & approval queue (human approval required), topology links/dependencies, site/network topology UI. | Medium | Phase 3 |
| **Phase 8** | Incidents & Root-Cause | Persist events/alerts/incidents, wire `IncidentEngine` to `PollingWorker` & `TopologyManager`, add `get_incidents_in_period`, incidents UI. | Medium | Phases 3 & 7 |
| **Phase 9** | Engineer & Change Management | Persist engineers/shifts/tasks/maintenance/changes, fix `approve_change` & `two_person_approver_id`, persist emergency kill switch, controlled network ops executors + audit log. | High | Phases 1 & 8 |
| **Phase 10** | Notifications & Helpdesk | Fix `NotificationEngine` (`test_channel`, `send_notification`, browser delivery), encrypted channel configs, wire `HelpdeskImportEngine` API/UI. | Medium | Phases 6 & 8 |
| **Phase 11** | Analytics & Reporting | Wire `AnalyticsEngine` to DB metrics/incidents/engineers, CSV/Excel/PDF exports, SLA & uptime reports UI. | Medium | Phases 8–10 |
| **Phase 12** | Optional AI Intelligence | Wire `AIEngine` API/UI (disabled by default), enforce facts-vs-hypotheses & no autonomous actions. | Low–Medium | Phases 8 & 11 |
| **Phase 13** | Production Hardening & Portable Deployment | Full 29-page UI audit, rate limiting, CSRF, PostgreSQL migration test, Windows 11 `BACKUP_NOC.bat` fix, Task Scheduler auto-start & drive-letter-change E2E test. | High | All phases |
