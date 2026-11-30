# Architecture Design — Phase 0

## 1. System Architecture Overview
This project uses a **modular monolith** architecture designed for portability, configurability, and extensibility. The core is built in Python with FastAPI as the REST API framework, SQLAlchemy 2.0 for the ORM layer (asyncio support), and SQLite as the initial portable database engine with a PostgreSQL migration path.

## 2. Component Breakdown

### 2.1 Core Layer
- **Application bootstrap & configuration:** Portable storage-location resolver, environment loading, startup/shutdown hooks.
- **Logging system:** Structured JSON logging (human-readable format for development, structured for production), with file rotation and tenant isolation.
- **Error handling:** Global exception handlers, HTTP error response standardization, error context capture.

### 2.2 API Layer (FastAPI)
- **REST API endpoints** organized by domain (organizations, users, devices, monitoring, incidents, notifications, etc.).
- **RBAC enforcement** at the middleware level.
- **Tenant isolation** enforced at the database query level (never rely on frontend-only filtering).
- **OpenAPI documentation** auto-generated for API consumers and testing.

### 2.3 Database Layer (SQLAlchemy 2.0)
- **Entity-relationship model** with organization-owned tables.
- **Migration system:** Alembic-based migrations from the start; SQLite for initial portable deployment.
- **Connection pooling** with appropriate timeout settings for concurrent access.
- **WAL mode** for SQLite to handle concurrent reads from web interface and writes from monitoring workers.

### 2.4 Adapter & Plugin Framework
- **Device adapter interfaces** with standardized contract (connect, discover metrics, execute commands).
- **Adapter registry** for dynamic loading of vendor-specific adapters (MikroTik, Huawei OLT, generic SNMP, etc.).
- **Plugin discovery mechanism** via entry points or configurable paths.

### 2.5 Monitoring Engine
- **Asyncio-based polling workers** with per-device configurable intervals.
- **Metric collection & storage** in the database with timestamps.
- **Failure isolation** — one device failure should not impact monitoring of other devices.
- **Duplicate-worker prevention** via process locks or database state.

### 2.6 Incident & Alert Engine
- **Event-driven incident lifecycle** with state machine (new → acknowledged → investigating → escalated → resolved → closed).
- **Alert deduplication** based on fingerprinting (device + metric + threshold).
- **Correlation engine** for upstream/downstream incident relationships.

### 2.7 Notification Engine
- **Multiple channels:** Telegram, Email/SMTP, Generic webhook, Browser dashboard notifications.
- **Severity-based routing** with organization-specific configuration.
- **Cooldowns, deduplication, retry policies.**

### 2.8 Web Dashboard
- **Responsive UI** using a lightweight frontend framework (TailwindCSS for styling).
- **Pages** for all 30+ administrative and monitoring functions listed in the requirements.
- **Search, filtering, sorting, pagination** across all resource lists.
- **Bulk import/export** (CSV/Excel) for devices, customers, incidents.

### 2.9 Configuration System
- **Hierarchical organization model:** Platform → Organization → Region → Site → Network → Rack → Device.
- **Configurable hierarchy levels** — administrators can create/rename/reorder levels without source code changes.
- **Per-organization settings:** Credentials, monitoring policies, notification settings, customer configurations.

## 3. Data Flow
1. **Discovery:** Manual registration or automatic ICMP/SNMP discovery → devices enter "Awaiting Approval" state.
2. **Monitoring:** Async polling workers query devices via adapters (SNMP, SSH, RouterOS API, etc.) → metrics stored in database.
3. **Alerting:** Threshold violations → alerts generated → incident correlation → incident lifecycle.
4. **Notification:** Notification engine evaluates severity/threshold configuration → delivers via configured channels.
5. **Administration:** Web dashboard → configuration changes → API endpoints → adapter actions → result verification.

## 4. Tenant Isolation Strategy
- **Database-level:** Every table has an `organization_id` column (nullable for platform-level records).
- **Query-level:** Middleware automatically filters queries by the authenticated organization context.
- **API-level:** Endpoints accept `organization_id` parameter or infer from authenticated user's organization.
- **Security:** Backend validation prevents insecure direct object references; cross-tenant access returns 403 or appropriate error.

## 5. Storage Architecture
- **Primary data:** External portable SSD (all persistent data).
- **Application code:** Installed once, data directory portable.
- **Configuration:** `.env` files and JSON/YAML config relative to data directory.
- **Backups:** Manual and scheduled database dumps, configuration exports, credential-encrypted archives.

## 6. Deployment Model
- **Single instance:** One application process monitoring all organizations.
- **Windows service:** Optional background service for continuous operation.
- **Portable mode:** Application can be copied to another SSD and run without reconfiguration (drive-letter resolver adapts).
- **Future:** Potential for distributed monitoring agents or worker processes.