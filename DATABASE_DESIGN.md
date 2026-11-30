# Database Design — Phase 0

## 1. Philosophy
- **Normalized schema** to avoid data redundancy and ensure integrity.
- **Organization-owned model**: every tenant-owned record has an `organization_id` foreign key.
- **SQLite-first approach** with Alembic migrations for future PostgreSQL migration.
- **WAL mode** for SQLite concurrency between web reads and monitoring writes.
- **No ORM-only raw SQL bypass** — all data access goes through the defined repository layer.

## 2. Entity-Relationship Overview

### 2.1 Core Organizations
```text
organizations
- id (PK)
- name (unique, not null)
- description
- platform_admin_id (FK → users, nullable)
- created_at
- updated_at
- is_active
```

### 2.2 Users & Authentication
```text
users
- id (PK)
- organization_id (FK → organizations, not null)
- email (unique within organization, not null)
- full_name
- hashed_password (not null)
- is_active
- is_super_admin (platform-level only)
- last_login
- created_at
- updated_at
```

### 2.3 Roles & Permissions
```text
roles
- id (PK)
- name (unique within organization, not null)
- description
- is_system_role (boolean, default true for predefined roles)
- created_at

permissions
- id (PK)
- name (unique, not null)  -- e.g., "device:monitor:view", "network:edit"
- description
- created_at

role_permissions (junction)
- role_id (PK, FK → roles)
- permission_id (PK, FK → permissions)
```

### 2.4 Hierarchy Levels
```text
hierarchy_levels
- id (PK)
- organization_id (FK → organizations, not null)
- name (not null, e.g., "Region", "Site", "Network")
- display_order (integer, for ordering)
- is_system_level (boolean, default false)
- created_at

hierarchy_items
- id (PK)
- hierarchy_level_id (FK → hierarchy_levels, not null)
- parent_id (FK → hierarchy_items, self-referential, nullable)
- organization_id (FK → organizations, not null)
- name (not null)
- description
- metadata (JSON, optional)
- created_at
```

### 2.5 Devices / Assets
```text
devices
- id (PK)
- organization_id (FK → organizations, not null)
- hostname (not null)
- management_ip (not null, unique within organization)
- asset_category (not null, e.g., "router", "switch", "olt", "firewall", "wifi_router", "server", "other")
- vendor (not null, e.g., "MikroTik", "Huawei", "Cisco", "TP-Link", "D-Link", "Ruijie", "BDCOM", "VSOL", "C-DATA", "ECOM", "Generic")
- model (not null)
- firmware_version (not null, default "UNKNOWN")
- serial_number (nullable)
- site_id (FK → hierarchy_items, nullable, at "Site" level)
- network_id (FK → hierarchy_items, nullable, at "Network" level)
- rack_id (FK → hierarchy_items, nullable, at "Rack" level)
- capability_profile_id (FK → capability_profiles, nullable)
- status (enum: "online", "offline", "unreachable", "maintenance", "decommissioned", default "offline")
- last_successful_communication (datetime, nullable)
- last_failure (datetime, nullable)
- discovery_status (enum: "manual", "discovered", "identified", "awaiting_approval", "approved", "registered", default "manual")
- created_at
- updated_at
```

### 2.6 Device Profiles / Adapter Registry
```text
capability_profiles
- id (PK)
- name (not null, e.g., "mikrotik-routeros", "huawei_olt_s5720", "generic_snmp")
- vendor (not null)
- model_pattern (nullable, e.g., ".*", "S5720-52X-SI")
- firmware_min (nullable)
- firmware_max (nullable)
- supported_capabilities (JSON array of capability names)
- monitoring_interval (integer, seconds, default 60)
- snmp_udp_port (integer, nullable, default 161)
- created_at

adapters
- id (PK)
- capability_profile_id (FK → capability_profiles, not null)
- name (not null, e.g., "mikrotik_routeros_adapter")
- version (not null)
- is_active (boolean, default true)
- supports_snmp_v1 (boolean)
- supports_snmp_v2c (boolean)
- supports_snmp_v3 (boolean)
- supports_ssh (boolean)
- supports_cli (boolean)
- supports_routeros_api (boolean)
- supports_rest_api (boolean)
- supports_netconf (boolean)
- created_at
```

### 2.7 Credentials (Encrypted)
```text
credentials
- id (PK)
- organization_id (FK → organizations, not null)
- name (not null, e.g., "mikrotik-office-1")
- credential_type (not null, e.g., "snmp_v3", "ssh", "routeros_api", "snmp_v2c")
- kind (not null, e.g., "snmp_v1_community", "snmp_v3_authpriv", "ssh_password", "routeros_api_token")
- vendor (not null)
- model_filter (nullable, for matching to devices)
- config (JSON, encrypted storage — contains version-specific config, NOT plaintext secrets in database)
- encrypted_secret_blob (BLOB, encrypted at rest, contains the actual secret)
- key_identifier (string, references encryption key used)
- is_active (boolean, default true)
- created_at
- updated_at
```

### 2.8 Monitoring Policies
```text
monitoring_policies
- id (PK)
- organization_id (FK → organizations, not null)
- name (not null)
- description
- is_default (boolean, default false)
- polling_interval (integer, seconds, default 60)
- enabled_capabilities (JSON, which metric types to collect for devices using this policy)
- threshold_config (JSON, e.g., {"cpu": {"warning": 80, "critical": 95}, "memory": {"warning": 85, "critical": 95}})
- notification_config (JSON, which channels to use, cooldowns, deduplication settings)
- applicable_device_categories (JSON array, e.g., ["router", "switch"])
- created_at
- updated_at

device_monitoring_policy (junction)
- device_id (PK, FK → devices)
- monitoring_policy_id (FK → monitoring_policies)
```

### 2.9 Metrics / Events
```text
metrics
- id (PK)
- device_id (FK → devices, not null)
- capability_name (not null, e.g., "cpu_usage", "interface_traffic", "snmp_oid_value")
- value (float, not null)
- unit (nullable, e.g., "percent", "bits/sec", "ms")
- collected_at (datetime, not null, indexed)
- source (nullable, e.g., "snmp", "ssh", "routeros_api", "icmp")
- metadata (JSON, OID indices, interface indices, etc.)

events
- id (PK)
- device_id (FK → devices, not null)
- event_type (not null, e.g., "threshold_violation", "link_down", "device_status_change")
- severity (enum: "informational", "warning", "critical", default "warning")
- title (not null)
- description (nullable)
- start_at (datetime, not null)
- end_at (nullable, for resolved events)
- resolved_at (nullable)
- source (nullable)
- acknowledged_by (FK → users, nullable)
- acknowledged_at (datetime, nullable)
- incident_id (FK → incidents, nullable, for correlated events)
- created_at
```

### 2.10 Incidents
```text
incidents
- id (PK)
- organization_id (FK → organizations, not null)
- network_id (FK → hierarchy_items, nullable)
- site_id (FK → hierarchy_items, nullable)
- device_id (FK → devices, nullable)
- service_id (FK → hierarchy_items, nullable, for service dependencies)
- severity (enum: "informational", "warning", "critical", default "warning")
- status (enum: "new", "acknowledged", "investigating", "escalated", "resolved", "closed", default "new")
- evidence (JSON, captured data at incident creation)
- probable_cause (nullable)
- confidence (float, 0.0-1.0, default 0.5)
- recommended_checks (JSON, structured text)
- assigned_engineer_id (FK → users, nullable)
- acknowledged_by_id (FK → users, nullable)
- acknowledged_at (datetime, nullable)
- resolved_at (nullable)
- closed_at (nullable)
- resolution_notes (nullable)
- created_at
- updated_at
```

### 2.11 Alerts (Deduplication Source)
```text
alerts
- id (PK)
- device_id (FK → devices, not null)
- incident_id (FK → incidents, nullable)
- event_id (FK → events, nullable)
- alert_type (not null, e.g., "threshold_violation", "device_unreachable", "snmp_error")
- severity (enum: "informational", "warning", "critical")
- value (float, the metric value that triggered)
- threshold (float, the threshold that was crossed)
- unit (nullable)
- started_at (datetime, not null)
- ended_at (nullable, for deduplication)
- deduplication_fingerprint (string, hash of device+metric+threshold for dedup)
- created_at
```

### 2.12 Topology Links
```text
topology_links
- id (PK)
- organization_id (FK → organizations, not null)
- source_device_id (FK → devices, not null)
- target_device_id (FK → devices, not null)
- link_type (not null, e.g., "physical", "logical", "uplink", "downstream", "customer")
- description (nullable)
- cost (integer, nullable, for pathfinding)
- is_bidirectional (boolean, default true)
- created_at
```

### 2.13 Customers / Sessions
```text
customers
- id (PK)
- organization_id (FK → organizations, not null)
- customer_id (unique within organization, not null, e.g., subscriber ID)
- name (nullable)
- description (nullable)
- created_at
- updated_at

customer_sessions
- id (PK)
- customer_id (FK → customers, not null)
- device_id (FK → devices, nullable, the serving router/OLT)
- ip_address (not null)
- mac_address (nullable)
- pp PoE_username (nullable)
- status (enum: "online", "offline", "unknown", "stale", default "offline")
- first_seen_at (datetime, not null)
- last_seen_at (datetime, not null)
- office_site_id (FK → hierarchy_items, nullable)
- created_at
- updated_at
```

### 2.14 Engineers & Shifts
```text
engineers
- id (PK)
- organization_id (FK → organizations, not null)
- user_id (FK → users, unique, not null)  -- links to users table
- employee_id (nullable, external HR system ID)
- full_name (not null)
- email (nullable)
- phone (nullable)
- role_id (FK → roles, nullable)
- is_active (boolean, default true)
- default_shift_id (FK → shifts, nullable)
- created_at
- updated_at

shifts
- id (PK)
- organization_id (FK → organizations, not null)
- name (not null, e.g., "Day Shift", "Night Shift")
- description (nullable)
- start_time (time, not null)
- end_time (time, not null)
- days_of_week (JSON array of day indices, e.g., [0,1,2,3,4] for Mon-Fri)
- is_active (boolean, default true)
- created_at
- updated_at

engineer_availability
- id (PK)
- engineer_id (FK → engineers, not null)
- date (date, not null)
- is_available (boolean, default true)
- notes (nullable)
- created_at
- updated_at
```

### 2.15 Maintenance Windows
```text
maintenance_windows
- id (PK)
- organization_id (FK → organizations, not null)
- name (not null)
- description (nullable)
- start_at (datetime, not null, recurring pattern)
- end_at (datetime, not null, recurring pattern)
- applicable_devices (JSON, device IDs or categories or null = all)
- applicable_services (JSON, nullable)
- is_active (boolean, default true)
- created_at
- updated_at
```

### 2.16 Change Requests & Approvals
```text
change_requests
- id (PK)
- organization_id (FK → organizations, not null)
- title (not null)
- description (nullable)
- requested_by_id (FK → users, not null)
- proposed_changes (JSON, description of what will change)
- risk_classification (enum: "low", "medium", "high", "critical", default "low")
- status (enum: "pending", "approved", "rejected", "implemented", default "pending")
- approval_type (enum: "single", "two_person", default "single")
- approved_by_id (FK → users, nullable, for single approval)
- approved_at (datetime, nullable)
- two_person_approver_id (FK → users, nullable, for two-person approval)
- two_person_approved_at (datetime, nullable)
- implemented_at (datetime, nullable)
- created_at
- updated_at

approvals (junction for two-person)
- change_request_id (PK, FK → change_requests)
- approver_id (FK → users, not null)
- approved_at (datetime, not null)
```

### 2.17 Audit Log
```text
audit_log
- id (PK)
- organization_id (FK → organizations, not null)
- user_id (FK → users, nullable)
- action (not null, e.g., "device:create", "policy:update", "login")
- entity_type (not null, e.g., "device", "policy", "user")
- entity_id (not null, the record ID affected)
- changes (JSON, before/after state or details)
- ip_address (nullable)
- user_agent (nullable)
- timestamp (datetime, not null, indexed)
- created_at
```

### 2.18 Notifications & Notification History
```text
notification_channels
- id (PK)
- organization_id (FK → organizations, not null)
- name (not null, e.g., "telegram-channel-1", "smtp-outage")
- channel_type (not null, e.g., "telegram", "email", "webhook")
- config (JSON, encrypted — e.g., telegram bot token, SMTP settings, webhook URL — never plaintext secrets in code)
- is_active (boolean, default true)
- created_at
- updated_at

notification_history
- id (PK)
- organization_id (FK → organizations, not null)
- channel_id (FK → notification_channels, not null)
- recipient (nullable, e.g., telegram chat ID, email address)
- message_summary (not null)
- severity (enum: "informational", "warning", "critical")
- incident_id (FK → incidents, nullable)
- sent_at (datetime, not null)
- delivered (boolean, default false)
- delivery_attempts (integer, default 0)
- last_error (nullable)
- sent_at (datetime, not null)
```

### 2.19 Helpdesk Imports
```text
helpdesk_imports
- id (PK)
- organization_id (FK → organizations, not null)
- source_file_name (not null)
- source_file_hash (not null, for duplicate detection)
- import_type (enum: "csv", "excel", not null)
- column_mapping (JSON, user-defined field mapping)
- status (enum: "pending", "processing", "completed", "failed", default "pending")
- record_count (integer, total rows)
- processed_count (integer, successfully matched)
- error_count (integer, validation errors)
- errors (JSON, detailed error information)
- imported_at (datetime, nullable)
- completed_at (datetime, nullable)
- created_by_id (FK → users, not null)
```

### 2.20 Backups
```text
backups
- id (PK)
- organization_id (FK → organizations, nullable, null = platform-level)
- backup_type (enum: "database", "configuration", "full", "partial", not null)
- backup_file_name (not null, stored relative to data directory)
- backup_file_hash (not null, for integrity verification)
- encrypted_secret_support (boolean, indicates if secrets were encrypted in this backup)
- encryption_key_identifier (nullable, references the key used)
- size_bytes (integer, nullable)
- status (enum: "pending", "completed", "failed", default "pending")
- created_at
- completed_at (nullable)
- retention_until (date, nullable, for automated cleanup)
```

## 3. Migration Strategy
- **Alembic** migration framework from Day 1.
- **Initial migration:** Create all tables above with SQLite.
- **PostgreSQL migration path:** Alembic target_metadata configured for both SQLite and PostgreSQL. Data type adjustments:
  - SQLite → PostgreSQL: INTEGER → BIGINT for large tables, TEXT → VARCHAR/TEXT with length limits.
  - PostgreSQL-specific features: ENUM types for status columns, array columns for JSONB where beneficial.
- **Migration testing:** Every migration script tested against fresh SQLite startup and data preservation upgrade path.

## 4. Indexing Strategy
- Critical foreign key columns indexed automatically by SQLAlchemy FK constraints.
- **Organization filtering indexes:** `ix_<table>_organization_id` on all tenant-owned tables.
- **Status indexes:** `ix_devices_status`, `ix_incidents_status`, `ix_alerts_deduplication_fingerprint` (partial unique index for dedup).
- **Time-based queries:** `ix_metrics_collected_at`, `ix_events_start_at`, `ix_incidents_created_at` for common time-series queries.
- **Search indexes:** GIN or trigram indexes on name/description fields for hierarchy items and customers.

## 5. Concurrency & WAL Mode Configuration
```python
# SQLite connection configuration
engine = create_engine(
    "sqlite:///./data/noc.db",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    future=True,
)

# Session configuration
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

# WAL mode execution on first connection
with engine.connect() as conn:
    conn.execute(text("PRAGMA journal_mode=WAL"))
    conn.execute(text("PRAGMA synchronous=NORMAL"))
    conn.execute(text("PRAGMA busy_timeout=60000"))  # 60 second timeout for contended writes
    conn.commit()
```