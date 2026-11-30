# Key Decisions — Network NOC Platform

## 1. Architecture: Modular Monolith
**Decision:** Use a modular monolith architecture initially, not microservices.
**Rationale:** Claude Free Tier has limited context and output capacity. A modular monolith is simpler to develop, test, and deploy within constraints. The system should support a future transition to distributed monitoring agents without requiring a complete redesign.
**When to migrate:** When organization count or device count exceeds SQLite scalability limits (expected at 100+ devices), migrate to PostgreSQL with horizontal scaling.

## 2. Database: SQLite First, PostgreSQL Migration Path
**Decision:** Start with SQLite for portable installation; plan PostgreSQL migration from Day 1.
**Rationale:** 
- SQLite is sufficient for initial deployment with up to 100 devices (design target, not hard limit).
- Portable — no external database server required for initial Windows installation.
- Avoids Docker requirement for initial deployment.
- Alembic migrations configured for both SQLite and PostgreSQL from the start.
**Migration trigger:** When device count or organization count exceeds SQLite performance thresholds, or when concurrent write operations from multiple monitoring workers cause contention.

## 3. Storage: Portable External SSD
**Decision:** External portable SSD is the primary project and data storage location. Never hardcode drive letter N:.
**Rationale:** 
- SSD may be moved between Windows 11 computers.
- Drive-letter changes (D:, E:, N:, etc.) must be handled gracefully.
- All persistent application data remains on the external SSD.
- Application detects its own project installation directory at startup.
- Configurable data directory resolved relative to project root.
**Implementation:** Dynamic path resolver that inspects the executable/script root directory and resolves all data/config/log/backup paths relative to that root.

## 4. Python Version: Target 3.13, Develop with 3.10+
**Decision:** Target Python 3.13 for deployment; develop/test with Python 3.10+ in the sandboxed environment.
**Rationale:** 
- Python 3.13 has performance improvements in asyncio, improved error messages, and better UTF-8 mode.
- Pydantic v2 with Rust core (`pydantic-core`) provides exceptional performance and low memory overhead — critical for 8 GB RAM constraints.
- Most critical dependencies (FastAPI, SQLAlchemy 2.0, Passlib, etc.) support Python 3.13 reliably.
- Document any incompatibilities and provide fallback procedures.

## 5. Adapter Framework: Standardized Interface Contract
**Decision:** Every adapter must implement the standardized `DeviceAdapter` protocol with `connect`, `discover_capabilities`, and `collect_metrics` methods.
**Rationale:** 
- Enables dynamic adapter loading and device profile assignment.
- Allows administrators to add new vendor adapters without source code changes.
- Facilitates plugin installation and compatibility checking.
- Ensures consistency across all vendor-specific implementations.
**Enforcement:** On startup, the application validates that every registered adapter implements the required methods; non-compliant adapters are logged as warnings and disabled for new devices.

## 6. Tenant Isolation: Database + Query Level
**Decision:** Enforce tenant isolation at the database query level, never rely on frontend filtering alone.
**Rationale:** 
- Prevents insecure direct object references and cross-tenant access.
- Even if frontend URLs are manipulated, backend validates organization ownership.
- Every tenant-owned table has an `organization_id` column.
- Middleware automatically filters queries by the authenticated user's organization context.
- Cross-tenant access returns 403 Forbidden or 404 Not Found (never leaks existence of records).

## 7. Credential Storage: Encrypted at Rest
**Decision:** Credentials stored encrypted in the database; decryption keys managed separately.
**Rationale:**
- Never hardcode passwords, SNMP communities, API tokens, or SMTP passwords.
- Use Fernet encryption (cryptography library) for credential blobs.
- Encryption keys stored outside the database — configured via environment or key management system.
- Secrets masked in logs; any credential-adjacent data automatically redacted.
- Credential rotation supported via web interface with audit logging.

## 8. Monitoring Engine: Asyncio with Per-Device Intervals
**Decision:** Asyncio-based polling workers with per-device configurable polling intervals.
**Rationale:**
- Resource-efficient for 8 GB RAM constraint.
- Separate fast availability checks from slower detailed metric collection.
- Configurable concurrency limits prevent overwhelming the system.
- Failure isolation: one device failure should not impact monitoring of other devices.
- Duplicate-worker prevention via process locks or database state.
- Polling priority system for critical devices.

## 9. Incident Lifecycle: State Machine with Configurable Severity
**Decision:** Incident lifecycle with states (new → acknowledged → investigating → escalated → resolved → closed) and configurable severity levels (informational, warning, critical).
**Rationale:**
- Clear, predictable incident progression.
- Maintenance suppression does not erase historical events.
- Alert deduplication based on fingerprinting (device + metric + threshold).
- Correlation engine for upstream/downstream relationships.
- Root-cause hypotheses distinguished from confirmed facts.

## 10. Web Dashboard: Responsive, No Source-Code Editing for Configuration
**Decision:** Browser interface is a core part of the product; normal configuration through web UI, not source code editing.
**Rationale:**
- Administrators should configure organizations, networks, sites, devices, credentials, monitoring policies, notifications, users, and integrations through the web interface.
- Adding another network or device must not require modifying application source code.
- Device profiles and adapter configuration are selectable through the web interface.
- Bulk import/export for devices, customers, reports.

## 11: No AI Required for Core Operation
**Decision:** AI is an optional module; core monitoring, alerting, incident handling, and reporting must function when AI is disabled.
**Rationale:**
- Avoids dependency on external AI APIs or local AI models for basic operation.
- Ensures reliability — the platform works even without AI availability.
- AI recommendations must distinguish facts from hypotheses.
- AI must never autonomously execute disruptive network operations.
- Explicit human authorization required for any action.

## 12: Development Phases — Controlled, Gates Between Each
**Decision:** Develop in 13 controlled phases with gate criteria between each phase.
**Rationale:**
- Manages token limitations (Claude Free Tier).
- Ensures each phase is complete before moving to the next (implementation, validation, tests, documentation).
- Provides clear exit criteria and deliverables for each phase.
- Allows pausing and resuming without losing progress.
- Each phase has specific gate criteria that must be met before proceeding.

## 13: Backup and Recovery — Manual + Scheduled, Verified
**Decision:** Both manual and scheduled backup support with restore verification; secrets backed up securely with documented encryption and recovery-key process.
**Rationale:**
- Database backups (SQLite dump).
- Configuration exports (JSON/YAML, secrets redacted or encrypted).
- Organization settings, device profiles, monitoring policies, notification settings.
- Retention policy with configurable retention_until dates.
- Never overwrite the only good backup.
- Backup integrity checks (hash verification).
- Recovery instructions documented.

## 14: Documentation — Beginner-Friendly, PowerShell Commands
**Decision:** Documentation is beginner-friendly; exact Windows PowerShell commands provided where necessary.
**Rationale:**
- User should not need advanced Python knowledge to operate the application.
- Installation, first startup, organization setup, device registration, SNMP configuration, etc., all have step-by-step guides.
- PowerShell commands for Windows startup, service management, backup/restore, SSD migration.
- CLAUDE.md file for developer onboarding (if using Git).

## 15: Security by Design — Tenant Isolation from Day One
**Decision:** Strict tenant isolation implemented from the first commit; every table has organization_id; middleware enforces it.
**Rationale:**
- Multi-organization deployment is a core requirement (Phase 0 spec).
- Cross-tenant data access is a critical security vulnerability.
- Frontend filtering is insufficient — backend validation is mandatory.
- Even the authentication system operates within an organization context.
- Super administrators have cross-org access but are audited and limited.