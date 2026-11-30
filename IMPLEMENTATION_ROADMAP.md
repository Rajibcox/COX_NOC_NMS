# Implementation Roadmap — Phase 0 Completion and Phase 1 Gate

## 1. Phase 0: Environment Discovery and Architecture Design
**Status:** COMPLETE — All documentation files created.

### 1.1 Deliverables Produced
- **ARCHITECTURE.md** — System architecture, component breakdown, data flow, tenant isolation strategy, storage architecture, deployment model.
- **DATABASE_DESIGN.md** — Complete normalized schema with 23 entity definitions (organizations, users, roles, permissions, hierarchy, devices, capability profiles, adapters, credentials, monitoring policies, metrics, events, incidents, alerts, topology links, customers, sessions, engineers, shifts, maintenance windows, change requests, approvals, audit log, notifications, helpdesk imports, backups).
- **SECURITY_DESIGN.md** — Authentication (Argon2id), RBAC (7 roles, granular permissions), tenant isolation (database + query level), credential encryption (Fernet/encrypted blobs), API security (rate limiting, CSRF, input validation), file upload security, SNMPv3 security, session security, audit logging.
- **ADAPTER_SPECIFICATION.md** — Standardized adapter interface contract, 16 required adapter targets (MikroTik RouterOS, Generic SNMP, Huawei OLT, VSOL OLT, BDCOM OLT, DBC OLT, C-DATA OLT, ECOM OLT, Generic OLT, Huawei switches, D-Link switches, Ruijie switches, TP-Link switches, Cisco switches, MikroTik switches, Generic switches), compatibility registry structure, plugin framework.
- **COMPATIBILITY_MATRIX.md** — Full vendor/model/firmware catalog (routers, switches, OLT, Wi-Fi, servers, network services), capability cross-reference, testing status summary, adapter development priority, MIB repository structure, compatibility assurance policy.
- **ENVIRONMENT_REPORT.md** — Development/target environment, Python 3.13 compatibility assessment, storage & portability considerations.

### 1.2 Identified Risks
- **Physical device availability:** Most adapter validation requires access to specific vendor hardware. Mitigation: use simulated/mock devices for initial development; document validation status clearly.
- **MIB availability:** Vendor-specific MIBs may not be freely available. Mitigation: administrators can upload MIB files; standard OIDs used as fallback.
- **Python 3.13 dependency compatibility:** Some niche packages may lag. Mitigation: documented fallback procedures; test early.
- **SQLite concurrency at scale:** 100+ devices with async writes. Mitigation: WAL mode, busy_timeout, coordinated database writer, PostgreSQL migration path.
- **SSD portability:** Drive-letter changes on Windows. Mitigation: dynamic path resolver at startup; never hardcode drive letters.

### 1.3 Gate Criteria for Phase 1
✅ Architecture and environment findings documented
✅ Database design complete with organization-owned model
✅ Security design with RBAC and tenant isolation specified
✅ Adapter specification with 16 target adapters defined
✅ Compatibility matrix with testing status for all vendor categories
✅ Implementation roadmap with phased approach
✅ All project control files initialized

**Gate:** All above items approved before Phase 1 begins.

## 2. Phase 1: Project Foundation
**Gate Criteria:** No cross-tenant data access; migrations and startup tests pass.

### Phase 1 Tasks (in order)
1. **Project structure creation** — Directory layout matching ARCHITECTURE.md suggestion.
2. **Configuration system** — Portable storage-location resolver, `.env` handling, config JSON/YAML loading.
3. **Logging system** — Structured JSON logging with file rotation, tenant isolation.
4. **Database connection** — SQLAlchemy 2.0 async engine, SQLite setup, WAL mode configuration.
5. **Database migrations** — Alembic initialized with all 23 table migration scripts from DATABASE_DESIGN.md.
6. **Authentication module** — FastAPI users, Argon2id password hashing, JWT session management, login/logout endpoints.
7. **Organization model** — Organization CRUD, platform super-admin setup.
8. **Tenant isolation middleware** — Automatic organization_id filtering on all queries.
9. **Initial web interface** — Login page, platform overview dashboard (read-only, metrics summary).
10. **Application health endpoint** — `/health` endpoint returning system status.

### Phase 1 Exit Criteria
- Application starts successfully with `python main.py` (or equivalent).
- SQLite database created with all tables from migrations.
- User can register/log in via web interface.
- No cross-tenant data access possible (tested via API).
- Health endpoint returns expected status.
- All foundational functionality tested and passing.

## 3. Phase 2: Generic Asset Core
### Phase 2 Exit Criteria
- Generic assets can be registered and configured through web interface.
- Device profiles can be created and assigned to devices.
- Adapter registry populated and functional.
- Bulk import/export (CSV) of devices works.

## 4. Phase 3: Communication and Monitoring Engine
### Phase 3 Exit Criteria
- Multiple simulated devices can be monitored reliably.
- No duplicate workers.
- Monitoring dashboard shows live metrics.
- Polling configuration is adjustable per device/organization.

## 5. Phase 4: MikroTik Adapter
### Phase 4 Exit Criteria
- Demonstrate validated functionality against available MikroTik hardware or clearly labeled mocks.
- Router identification working.
- System health, interfaces, traffic, errors, PPPoE, DHCP, IP/MAC, routing, BGP, OSPF, logs, and supported diagnostics operational.

## 6. Phase 5: OLT and Switch Adapters
### Phase 5 Exit Criteria
- Every capability has documented support and validation status.
- Generic SNMP adapter functional.
- OLT profile framework operational.
- Huawei, VSOL, BDCOM, DBC, C-DATA and ECOM adapter targets configured.
- Generic OLT profile operational.
- Switch profile framework operational.
- Huawei, D-Link, Ruijie, TP-Link, Cisco and MikroTik adapter targets configured.
- Generic switch profile operational.

## 7. Phase 6: Customer Visibility
### Phase 6 Exit Criteria
- PPPoE sessions, DHCP leases, IP/MAC correlation, customer records, office-wise statistics, Wi-Fi router reachability operational.
- Customer/session monitoring works where supported.
- Unknown-data handling clearly labeled.

## 8. Phase 7: Discovery and Topology
### Phase 7 Exit Criteria
- Discovery respects configured boundaries and requires approval before registration.
- Asset relationships, topology map, dependency configuration operational.
- Multi-point probes and traceroute functional.

## 9. Phase 8: Incident Intelligence
### Phase 8 Exit Criteria
- Event engine, alert deduplication, incident correlation, severity, incident lifecycle operational.
- Root-cause hypotheses distinguished from facts.
- Maintenance suppression does not erase historical events.
- Correlated failures demonstrated without excessive duplicate incidents.

## 10. Phase 9: Engineer and Change Management
### Phase 9 Exit Criteria
- Engineer accounts, RBAC, shifts, tasks, maintenance, escalations, approvals, audit records operational.
- Controlled network operations enforce permissions and approvals.
- Test permissions and unauthorized operation rejection.

## 11. Phase 10: Notifications and Helpdesk
### Phase 10 Exit Criteria
- Telegram, email, webhook, browser notifications operational.
- Per-organization policies functional.
- CSV import, Excel import, complaint correlation functional.
- Test notification delivery, import validation and tenant separation.

## 12. Phase 11: Analytics and Reports
### Phase 11 Exit Criteria
- Device health trends, bandwidth history, capacity utilization, customer statistics, incident reports, engineer reports, availability reports, scheduled summaries operational.
- Reports verified against stored data.

## 13. Phase 12: Optional AI Module
### Phase 12 Exit Criteria
- Provider-independent AI integration built.
- Kept disabled by default.
- Test operation with AI unavailable.
- Core monitoring works normally without AI.

## 14. Phase 13: Production Hardening and Portable Deployment
### Phase 13 Exit Criteria
- Windows startup operational.
- Background service operation.
- SSD portability (drive-letter change recovery).
- Backup and restore tested.
- Security review completed.
- Performance tests on 8 GB RAM environment.
- Documentation complete.
- Installation scripts functional.
- Upgrade procedure documented.
- Final acceptance testing: restart Windows, move SSD to another Windows 11 PC — project works without rebuilding.

## 15. Project Control Files Maintenance
Throughout all phases, maintain:
- PROJECT_STATUS.md — updated after each completed task.
- NEXT_TASK.md — exact next instructions.
- TASK_QUEUE.md — remaining work items.
- CHANGELOG.md — changes recorded.
- DECISIONS.md — architectural decisions.
- KNOWN_ISSUES.md — identified issues and resolutions.
- TEST_RESULTS.md — test outcomes.
- COMPATIBILITY_MATRIX.md — updated as new devices validated.
- DEPLOYMENT_GUIDE.md — end-user deployment instructions.