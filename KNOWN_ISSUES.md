# Known Issues — Network NOC Platform

This file documents all known issues, limitations, and workarounds for the current development state.

## 1. Physical Device Availability
**Issue:** Most adapter validation requires access to specific vendor hardware (MikroTik, Huawei OLT, Cisco switches, etc.).
**Impact:** Many capabilities are marked NOT_TESTED or PARTIAL in the compatibility matrix; cannot demonstrate fully validated functionality against real hardware for all vendor categories.
**Workaround:** Use simulated/mock devices for initial development and unit testing. All simulated tests are clearly labeled as such. A hardware validation matrix is maintained showing which functions have been tested and which remain untested.
**Status:** Ongoing — administrators should expect some capabilities to have unknown validation status until physical hardware is available for testing.

## 2. Vendor MIB Availability
**Issue:** Vendor-specific MIB files for OLT devices (Huawei, VSOL, BDCOM, DBC, C-DATA, ECOM) may not be freely available or may require registration with the vendor.
**Impact:** Huawei OLT, VSOL OLT, and other OLT adapters rely on validated MIBs; without them, some optical metrics (RX/TX power, LOS events) cannot be reliably collected.
**Workaround:** 
- Administrators can upload validated MIB files via the web interface (future feature).
- Standard SNMP OIDs used as fallback; optical-specific metrics reported as UNKNOWN when MIB not available.
- Generic SNMP adapter probes device and reports what OIDs are parseable.
**Status:** Mitigation in development — MIB upload feature planned for Phase 5.

## 3. Python 3.13 Dependency Compatibility
**Issue:** Some niche Python packages may not support Python 3.13 reliably at the time of initial development.
**Impact:** If a critical dependency lacks Python 3.13 support, the development environment (Python 3.10 in sandbox) must be used, or a compatible fallback installation procedure documented.
**Workaround:** 
- Document any incompatibilities in ENVIRONMENT_REPORT.md.
- Provide fallback Python 3.10+ installation procedure.
- Test critical dependencies early in Phase 1.
**Status:** Monitoring — will be resolved when dependencies are confirmed or alternatives found.

## 4. SQLite Concurrency at Scale
**Issue:** SQLite WAL mode may experience contention with 100+ devices having async monitoring workers writing simultaneously.
**Impact:** Database locking errors, failed metric collection, potential data corruption if not configured correctly.
**Workaround:** 
- WAL mode enabled with `PRAGMA synchronous=NORMAL` and `PRAGMA busy_timeout=60000` (60 second timeout).
- Single coordinated database-writer strategy (one background task handles all writes).
- Connection pooling with appropriate timeout settings.
- PostgreSQL migration path documented and tested from Phase 1 onward.
**Status:** Architecture includes mitigation; tested in Phase 1 gate.

## 5. SSD Portability — Drive-Letter Changes
**Issue:** Windows drive-letter changes (e.g., SSD moved from N: to D:) may cause the application to fail to find its data directory.
**Impact:** Application startup failure; database inaccessible; monitoring workers stopped abruptly.
**Workaround:** 
- Dynamic path resolver at startup inspects the project installation directory.
- All paths (data/, config/, logs/, backups/) resolved relative to project root, not hardcoded drive letters.
- On SSD disconnection, monitoring tasks stop gracefully; on reconnection, services recover automatically.
- Application provides safe startup/shutdown process; users can reconfigure data directory via `.env` if drive letter changes.
- Backup and restore procedures documented for drive-letter change scenarios.
**Status:** Implementation requirement — path resolver built into Phase 1 foundation.

## 6. No Physical Network Devices Available for Testing
**Issue:** The development environment has no access to physical MikroTik routers, OLTs, switches, or Wi-Fi routers for adapter validation.
**Impact:** Adapters are developed against simulated/mock devices; real-device validation deferred to Phase 4 onward when hardware becomes available.
**Workaround:** 
- All adapter development includes mock device simulations with clearly labeled results.
- Compatibility matrix documents testing status for each vendor/model/firmware combination.
- Unit tests use mocked SNMP responses, RouterOS API responses, etc.
- Integration tests use recorded device responses where available.
- Hardware validation matrix maintained and updated as testing progresses.
- Users adding new hardware should follow the adapter development process and validate compatibility through the web interface.
**Status:** Planned — mock infrastructure will be built in Phase 2-3.

## 7. MIB Parsing and OID Resolution
**Issue:** SNMP OID resolution may fail for devices with non-standard MIB deployments or custom OID branches.
**Impact:** Metrics that depend on specific OIDs may report UNKNOWN or fail to collect.
**Workaround:** 
- Generic SNMP adapter uses standard MIBs (IF-MIB, HOST-RESOURCES-MIB) as primary source.
- Vendor-specific MIBs loaded when available and validated.
- Administrators can upload custom MIB files via web interface (future).
- Unknown OIDs always reported as `UNKNOWN`; never fabricated.
- Adapter-specific OID profiles document which OIDs are expected for which vendor/model/firmware.
**Status:** Standard OIDs validated; vendor MIBs in development.

## 8. Multi-Organization Isolation — Initial SQLite Limitations
**Issue:** SQLite may have performance limitations with many organizations and concurrent cross-organization queries.
**Impact:** As the number of organizations grows, write contention and query performance may degrade.
**Workaround:** 
- Organization isolation enforced at query level via middleware (not a storage limitation per se).
- When organization count exceeds SQLite capacity, documented PostgreSQL migration path available.
- Each organization's data remains organization-scoped; cross-organization queries are explicitly permitted only for platform super-admins with audit logging.
**Status:** SQLite sufficient for initial deployments; PostgreSQL migration documented.

## 9. Credential Encryption Key Management
**Issue:** If the encryption key used for credential blobs is lost, all device credentials become inaccessible.
**Impact:** Devices lose monitoring capability until credentials are re-configured.
**Workaround:** 
- Encryption key identifier stored in credentials table and in `.env` or key management system.
- Key rotation procedure documented.
- Credentials can be re-configured via web interface (requires re-entering secrets).
- Backup strategy includes encryption keys (separate from database backup).
- Recovery key process documented in deployment guide.
**Status:** Key management documented in SECURITY_DESIGN.md and DEPLOYMENT_GUIDE.md (planned).

## 10. Helpdesk Integration — No Known API
**Issue:** The existing Helpdesk system has no known API; integration relies on CSV/Excel imports only.
**Impact:** Automated real-time complaint-to-network correlation is not available; batch import only.
**Workaround:** 
- CSV/Excel import with configurable column mapping is the initial functionality.
- Matching using available fields (Customer ID, Username, IP address, MAC address, Site/office, Complaint timestamp).
- Configurable matching confidence — does not automatically modify or close complaints in external Helpdesk.
- Webhook/API integration planned as future optional adapter if Helpdesk later supports it.
**Status:** CSV/Excel import functionality implemented in Phase 10; API integration deferred.

## 11. AI Module — Optional but Not Yet Built
**Issue:** AI-assisted NOC features (explain failures, summarize incidents, etc.) are planned as Phase 12 optional module and not yet implemented.
**Impact:** Core monitoring works without AI, but AI features are unavailable at initial deployment.
**Workaround:** 
- AI module kept disabled by default.
- Core monitoring, alerting, incident handling, and reporting function normally without AI.
- Provider-independent architecture designed for later integration (external AI APIs, local Ollama models).
- AI recommendations always distinguish facts from hypotheses; never autonomously execute disruptive operations.
**Status:** Planned for Phase 12; core functionality unaffected.

## 12. Web Dashboard — Initial Pages Missing
**Issue:** Phase 0 documentation describes 30+ dashboard pages, but actual web interface implementation begins in Phase 1; initial deployment will have limited pages.
**Impact:** Administrators cannot configure all settings through the web interface immediately; some may require direct `.env` or database manipulation until UI pages are built.
**Workaround:** 
- Phase 1 implements minimum viable web interface: login, platform overview, basic device management.
- Additional pages added in subsequent phases per the roadmap.
- Configuration via `.env` and direct database access available for power users until UI pages exist.
- Priority given to: login, organization setup, device registration, monitoring policies, notifications.
**Status:** UI development per phased roadmap; see IMPLEMENTATION_ROADMAP.md for page priority.

## 13. RouterOS Management Actions — Read-Only Default
**Issue:** By default, the application operates in read-only mode; network-changing operations (interface enable/disable, PPPoE disconnect, VLAN modification, etc.) require explicit authorization and approval workflows.
**Impact:** Administrators expecting immediate device configuration capabilities may find operations blocked by permission and approval checks.
**Workaround:** 
- Read-only mode is the default and recommended operating mode.
- Network management actions require: authentication, permission verification, device capability verification, explicit confirmation, approval (if policy requires it), audit logging, result verification, failure handling.
- Emergency kill switch disables all network-changing operations.
- Two-person approval configurable for risky operations (risk_classification >= "high").
- Management actions documented with before/after records.
**Status:** Security requirement — read-only default is intentional and non-negotiable.

## 14. Bulk Import/Export — CSV/Excel Format Assumptions
**Issue:** Bulk import/export assumes certain CSV/Excel column structures; files with different formats may have lower matching confidence.
**Impact:** Import may fail or require manual column mapping adjustment for non-standard file formats.
**Workaround:** 
- Configurable column mapping — administrators map file columns to database fields.
- Import preview shows first 5 rows with detected fields.
- Configurable matching confidence — system suggests matches, administrator confirms.
- Do not assume all files contain every field; provide fallback for missing data.
- Excel import uses SheetJS library; CSV import uses Python csv module.
**Status:** Import functionality implemented in Phase 10 with configurable matching.

## 15. Notification Credentials — Not Exposed in Browser
**Issue:** Notification channel configurations (Telegram bot tokens, SMTP passwords, webhook URLs) must be stored encrypted and never exposed through browser APIs.
**Impact:** If not implemented correctly, credentials could leak through browser developer tools or API responses.
**Workaround:** 
- All notification channel configs stored encrypted in database (Fernet encryption).
- `config` column contains encrypted blob; actual values never in logs, responses, or exports.
- Test notification feature operates without exposing the full credential; only tests connectivity.
- Browser never receives plaintext secrets; API responses omit `config` field or mask sensitive portions.
- Secret masking in logs automatic via configured filters.
**Status:** Implementation requirement — documented in SECURITY_DESIGN.md and DEPLOYMENT_GUIDE.md.

## 16. Single-Instance Locking
**Issue:** Multiple application instances writing to the same SQLite database may cause corruption.
**Impact:** Data loss or database file corruption if two instances run simultaneously.
**Workaround:** 
- Single-instance locking at startup — if another instance is detected, the new instance exits with a message.
- Coordinate via PID file or database-level lock.
- Cloud/deployed versions use PostgreSQL with proper connection pooling and transaction isolation.
- For portable SSD use case: only one instance should access the SSD at a time; safe removal/ejection procedures documented.
**Status:** Startup locking implemented in Phase 1; PostgreSQL migration handles concurrent access better.

## Last Updated
2026-11-26

## Resolution Workflow
When a known issue is resolved:
1. Move the issue item to RESOLVED section with date and resolution details.
2. Update COMPATIBILITY_MATRIX.md if adapter validation status changes.
3. Update TEST_RESULTS.md with new test outcomes.
4. Update PROJECT_STATUS.md with current status.
5. Document the resolution path for future reference.