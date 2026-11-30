# Network NOC Platform - API Reference

## Base URL
```
http://<host>:<port>/api
```

## Authentication

All endpoints require authentication via JWT Bearer token:
```
Authorization: Bearer <access_token>
```

### Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "securepassword"
}
```

Response:
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 1440
}
```

### Refresh Token
```http
POST /api/auth/refresh
Authorization: Bearer <refresh_token>
```

### Logout
```http
POST /api/auth/logout
Authorization: Bearer <access_token>
```

---

## Organizations

### List Organizations (Super Admin)
```http
GET /api/organizations
Authorization: Bearer <token>
```

### Create Organization (Super Admin)
```http
POST /api/organizations
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Acme ISP",
  "description": "Internet Service Provider",
  "platform_admin_id": "uuid-of-admin-user"
}
```

### Get Organization
```http
GET /api/organizations/{org_id}
Authorization: Bearer <token>
```

### Update Organization
```http
PUT /api/organizations/{org_id}
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Updated Name",
  "description": "Updated description",
  "is_active": true
}
```

---

## Users & Roles

### List Users (Org Admin)
```http
GET /api/organizations/{org_id}/users
Authorization: Bearer <token>
```

### Create User
```http
POST /api/organizations/{org_id}/users
Authorization: Bearer <token>
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword",
  "full_name": "John Doe",
  "role_id": "uuid-of-role"
}
```

### List Roles
```http
GET /api/organizations/{org_id}/roles
Authorization: Bearer <token>
```

---

## Hierarchy

### List Hierarchy Levels
```http
GET /api/organizations/{org_id}/hierarchy/levels
Authorization: Bearer <token>
```

### Create Hierarchy Level
```http
POST /api/organizations/{org_id}/hierarchy/levels
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Site",
  "display_order": 2,
  "parent_level_id": "uuid-of-region-level"
}
```

### List Hierarchy Items
```http
GET /api/organizations/{org_id}/hierarchy/items?level_id={level_id}&parent_id={parent_id}
Authorization: Bearer <token>
```

### Create Hierarchy Item
```http
POST /api/organizations/{org_id}/hierarchy/items
Authorization: Bearer <token>
Content-Type: application/json

{
  "level_id": "uuid-of-level",
  "name": "Main Office",
  "parent_id": "uuid-of-parent",
  "metadata": {"address": "123 Main St", "coordinates": "lat,lng"}
}
```

---

## Devices (Assets)

### List Devices
```http
GET /api/organizations/{org_id}/devices?category=router&status=online&limit=50&offset=0
Authorization: Bearer <token>
```

### Get Device
```http
GET /api/organizations/{org_id}/devices/{device_id}
Authorization: Bearer <token>
```

### Register Device
```http
POST /api/organizations/{org_id}/devices
Authorization: Bearer <token>
Content-Type: application/json

{
  "hostname": "router-01",
  "management_ip": "192.168.1.1",
  "asset_category": "router",
  "vendor": "MikroTik",
  "model": "RB4011",
  "firmware_version": "7.6",
  "serial_number": "SN123456",
  "site_id": "uuid-of-site",
  "credential_id": "uuid-of-credential",
  "capability_profile_id": "uuid-of-profile"
}
```

### Update Device
```http
PUT /api/organizations/{org_id}/devices/{device_id}
Authorization: Bearer <token>
Content-Type: application/json

{
  "hostname": "router-01-updated",
  "status": "maintenance",
  "tags": ["core", "production"]
}
```

### Delete Device
```http
DELETE /api/organizations/{org_id}/devices/{device_id}
Authorization: Bearer <token>
```

### Bulk Import Devices
```http
POST /api/organizations/{org_id}/devices/bulk
Authorization: Bearer <token>
Content-Type: multipart/form-data

file: <csv/xlsx file>
```

### Export Devices
```http
GET /api/organizations/{org_id}/devices/export?format=csv
Authorization: Bearer <token>
```

---

## Credentials

### List Credentials
```http
GET /api/organizations/{org_id}/credentials?type=snmp_v3&vendor=MikroTik
Authorization: Bearer <token>
```

### Create Credential
```http
POST /api/organizations/{org_id}/credentials
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "MikroTik SNMP v3",
  "credential_type": "snmp_v3",
  "vendor": "MikroTik",
  "config": {
    "username": "nocuser",
    "auth_protocol": "SHA",
    "priv_protocol": "AES"
  },
  "encrypted_secret": "encrypted-bytes-base64",
  "key_identifier": "key-001"
}
```

---

## Capability Profiles

### List Profiles
```http
GET /api/organizations/{org_id}/capability-profiles?vendor=MikroTik
Authorization: Bearer <token>
```

### Create Profile
```http
POST /api/organizations/{org_id}/capability-profiles
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "mikrotik-routeros-7x",
  "vendor": "MikroTik",
  "model_pattern": "RB.*|CCR.*",
  "supported_capabilities": ["ping", "snmp", "cpu", "memory", "interface_traffic"],
  "monitoring_interval": 60,
  "snmp_udp_port": 161
}
```

---

## Monitoring Policies

### List Policies
```http
GET /api/organizations/{org_id}/monitoring-policies
Authorization: Bearer <token>
```

### Create Policy
```http
POST /api/organizations/{org_id}/monitoring-policies
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Core Router Policy",
  "polling_interval": 30,
  "enabled_capabilities": ["cpu", "memory", "interface_traffic", "interface_errors"],
  "thresholds": {
    "cpu": {"warning": 80, "critical": 95},
    "memory": {"warning": 85, "critical": 95}
  },
  "notification_config": {
    "channels": ["telegram", "email"],
    "cooldown_minutes": 15
  }
}
```

### Assign Policy to Device
```http
POST /api/organizations/{org_id}/devices/{device_id}/monitoring-policy
Authorization: Bearer <token>
Content-Type: application/json

{
  "monitoring_policy_id": "uuid-of-policy"
}
```

---

## Monitoring & Metrics

### Get Device Metrics
```http
GET /api/organizations/{org_id}/devices/{device_id}/metrics?capability=cpu&start=2026-01-01&end=2026-01-02&period=daily
Authorization: Bearer <token>
```

### Get Latest Metric
```http
GET /api/organizations/{org_id}/devices/{device_id}/metrics/latest?capability=cpu
Authorization: Bearer <token>
```

### Get Interface Metrics
```http
GET /api/organizations/{org_id}/devices/{device_id}/interfaces/{interface_name}/metrics?start=...&end=...
Authorization: Bearer <token>
```

### Trigger Manual Poll
```http
POST /api/organizations/{org_id}/devices/{device_id}/poll
Authorization: Bearer <token>
Content-Type: application/json

{
  "capabilities": ["cpu", "memory", "interfaces"]
}
```

---

## Discovery

### List Discovery Jobs
```http
GET /api/organizations/{org_id}/discovery/jobs
Authorization: Bearer <token>
```

### Create Discovery Job
```http
POST /api/organizations/{org_id}/discovery/jobs
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Daily Network Scan",
  "target_networks": ["192.168.1.0/24", "10.0.0.0/8"],
  "exclude_networks": ["192.168.1.100/32"],
  "discovery_methods": ["icmp", "snmp"],
  "snmp_community": "public",
  "snmp_version": "2c",
  "scan_rate_limit": 50,
  "port_scan": true,
  "port_list": [22, 23, 80, 443, 161, 8728]
}
```

### Start Discovery Job
```http
POST /api/organizations/{org_id}/discovery/jobs/{job_id}/start
Authorization: Bearer <token>
```

### List Discovered Devices
```http
GET /api/organizations/{org_id}/discovery/devices?job_id={job_id}&status=awaiting_approval
Authorization: Bearer <token>
```

### Approve Device
```http
POST /api/organizations/{org_id}/discovery/devices/{device_id}/approve
Authorization: Bearer <token>
Content-Type: application/json

{
  "device_id": "uuid",
  "action": "approve",
  "notes": "Approved for monitoring"
}
```

### Reject Device
```http
POST /api/organizations/{org_id}/discovery/devices/{device_id}/reject
Authorization: Bearer <token>
Content-Type: application/json

{
  "device_id": "uuid",
  "action": "reject",
  "notes": "Not our equipment"
}
```

---

## Incidents

### List Incidents
```http
GET /api/organizations/{org_id}/incidents?status=new&severity=critical&limit=50
Authorization: Bearer <token>
```

### Get Incident
```http
GET /api/organizations/{org_id}/incidents/{incident_id}
Authorization: Bearer <token>
```

### Acknowledge Incident
```http
POST /api/organizations/{org_id}/incidents/{incident_id}/acknowledge
Authorization: Bearer <token>
Content-Type: application/json

{
  "engineer_id": "uuid-of-engineer",
  "notes": "Investigating"
}
```

### Resolve Incident
```http
POST /api/organizations/{org_id}/incidents/{incident_id}/resolve
Authorization: Bearer <token>
Content-Type: application/json

{
  "engineer_id": "uuid-of-engineer",
  "resolution_notes": "Fixed by restarting service",
  "root_cause": "Memory leak in routing process",
  "confidence": 0.9
}
```

### Add Root Cause Hypothesis
```http
POST /api/organizations/{org_id}/incidents/{incident_id}/hypothesis
Authorization: Bearer <token>
Content-Type: application/json

{
  "hypothesis": "BGP session flapping due to MTU mismatch",
  "confidence": 0.8,
  "basis": ["BGP logs show flap", "MTU 1500 vs 9000 on peer"]
}
```

---

## Alerts

### List Alerts
```http
GET /api/organizations/{org_id}/alerts?status=active&severity=critical
Authorization: Bearer <token>
```

### Acknowledge Alert
```http
POST /api/organizations/{org_id}/alerts/{alert_id}/acknowledge
Authorization: Bearer <token>
```

---

## Notifications

### List Channels
```http
GET /api/organizations/{org_id}/notifications/channels
Authorization: Bearer <token>
```

### Create Channel
```http
POST /api/organizations/{org_id}/notifications/channels
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "NOC Telegram",
  "channel_type": "telegram",
  "config": {
    "bot_token": "123456:ABC...",
    "chat_id": "123456789"
  },
  "severity_filter": ["warning", "critical"],
  "cooldown_minutes": 15
}
```

### Test Channel
```http
POST /api/organizations/{org_id}/notifications/channels/{channel_id}/test
Authorization: Bearer <token>
```

### Send Test Notification
```http
POST /api/organizations/{org_id}/notifications/send
Authorization: Bearer <token>
Content-Type: application/json

{
  "channel_type": "telegram",
  "recipient": "123456789",
  "message": "Test alert",
  "severity": "warning"
}
```

### Notification History
```http
GET /api/organizations/{org_id}/notifications/history?limit=100
Authorization: Bearer <token>
```

---

## Helpdesk Import

### Create Import Job
```http
POST /api/organizations/{org_id}/helpdesk/imports
Authorization: Bearer <token>
Content-Type: multipart/form-data

file: <csv/xlsx file>
column_mapping: {"customer_id": "Customer ID", "ip_address": "IP Address"}
```

### Parse Import File
```http
POST /api/organizations/{org_id}/helpdesk/imports/{import_id}/parse
Authorization: Bearer <token>
```

### Match Records
```http
POST /api/organizations/{org_id}/helpdesk/imports/{import_id}/match
Authorization: Bearer <token>
```

### Execute Import
```http
POST /api/organizations/{org_id}/helpdesk/imports/{import_id}/execute
Authorization: Bearer <token>
Content-Type: application/json

{
  "confidence_threshold": "medium"
}
```

### Import History
```http
GET /api/organizations/{org_id}/helpdesk/imports
Authorization: Bearer <token>
```

---

## Reports & Analytics

### Device Health Trend
```http
GET /api/organizations/{org_id}/reports/device-health?device_id={device_id}&metric=cpu&period=daily&start=2026-01-01&end=2026-01-31
Authorization: Bearer <token>
```

### Bandwidth Report
```http
GET /api/organizations/{org_id}/reports/bandwidth?device_id={device_id}&interface=eth1&period=daily&capacity_mbps=1000
Authorization: Bearer <token>
```

### Customer Statistics
```http
GET /api/organizations/{org_id}/reports/customers?office_site_id={site_id}
Authorization: Bearer <token>
```

### Incident Report
```http
GET /api/organizations/{org_id}/reports/incidents?start=2026-01-01&end=2026-01-31
Authorization: Bearer <token>
```

### Availability Report
```http
GET /api/organizations/{org_id}/reports/availability?device_id={device_id}&start=2026-01-01&end=2026-01-31&sla_target=99.9
Authorization: Bearer <token>
```

### Export Report
```http
GET /api/organizations/{org_id}/reports/export?report_type=incidents&format=pdf&start=2026-01-01&end=2026-01-31
Authorization: Bearer <token>
```

### Scheduled Reports
```http
GET /api/organizations/{org_id}/reports/scheduled
Authorization: Bearer <token>
```

### Create Scheduled Report
```http
POST /api/organizations/{org_id}/reports/scheduled
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Daily Incident Summary",
  "report_type": "incidents",
  "format": "pdf",
  "period": "daily",
  "recipients": ["noc@example.com"],
  "schedule_cron": "0 6 * * *",
  "filters": {"severity": ["critical", "warning"]}
}
```

---

## Change Management

### List Change Requests
```http
GET /api/organizations/{org_id}/changes?status=pending_approval
Authorization: Bearer <token>
```

### Create Change Request
```http
POST /api/organizations/{org_id}/changes
Authorization: Bearer <token>
Content-Type: application/json

{
  "title": "Add VLAN 200 to Core Switch",
  "description": "New VLAN for guest network",
  "requested_by_id": "uuid-of-engineer",
  "proposed_changes": {
    "action": "add_vlan",
    "vlan_id": 200,
    "ports": ["eth1", "eth2"]
  },
  "risk_classification": "medium",
  "approval_type": "two_person",
  "proposed_start": "2026-01-20T02:00:00Z",
  "proposed_end": "2026-01-20T04:00:00Z"
}
```

### Approve Change Request
```http
POST /api/organizations/{org_id}/changes/{change_id}/approve
Authorization: Bearer <token>
Content-Type: application/json

{
  "approver_id": "uuid-of-approver",
  "is_second_approver": false,
  "notes": "Approved for maintenance window"
}
```

### Execute Change
```http
POST /api/organizations/{org_id}/changes/{change_id}/execute
Authorization: Bearer <token>
```

### Network Operations
```http
POST /api/organizations/{org_id}/operations
Authorization: Bearer <token>
Content-Type: application/json

{
  "operation_type": "interface_enable",
  "target_device_id": "uuid-of-device",
  "target_interface": "eth1",
  "parameters": {"vlan": 200},
  "executed_by": "uuid-of-engineer",
  "change_request_id": "uuid-of-cr"
}
```

---

## Engineers & Scheduling

### List Engineers
```http
GET /api/organizations/{org_id}/engineers?role=network_engineer&is_active=true
Authorization: Bearer <token>
```

### Create Engineer
```http
POST /api/organizations/{org_id}/engineers
Authorization: Bearer <token>
Content-Type: application/json

{
  "user_id": "uuid-of-user",
  "full_name": "Jane Doe",
  "role": "network_engineer",
  "employee_id": "EMP-002",
  "email": "jane@noc.com",
  "default_shift_id": "uuid-of-shift"
}
```

### Create Shift
```http
POST /api/organizations/{org_id}/shifts
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Night Shift",
  "start_time": "22:00:00",
  "end_time": "06:00:00",
  "days_of_week": [0,1,2,3,4,5,6],
  "shift_type": "night"
}
```

### Get On-Duty Engineers
```http
GET /api/organizations/{org_id}/engineers/on-duty?at_time=2026-01-15T23:00:00
Authorization: Bearer <token>
```

### Tasks
```http
GET /api/organizations/{org_id}/tasks?assigned_to={engineer_id}&status=in_progress
Authorization: Bearer <token>

POST /api/organizations/{org_id}/tasks
Authorization: Bearer <token>
Content-Type: application/json

{
  "title": "Investigate high CPU on router-01",
  "assigned_to": "uuid-of-engineer",
  "created_by": "uuid-of-manager",
  "priority": "high",
  "due_at": "2026-01-20T18:00:00Z"
}
```

---

## Maintenance Windows

```http
GET /api/organizations/{org_id}/maintenance?status=active
Authorization: Bearer <token>

POST /api/organizations/{org_id}/maintenance
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Core Router Upgrade",
  "start_at": "2026-01-20T02:00:00Z",
  "end_at": "2026-01-20T06:00:00Z",
  "maintenance_type": "planned",
  "affected_devices": ["uuid-1", "uuid-2"],
  "responsible_engineer_id": "uuid-of-engineer"
}
```

---

## Topology

```http
GET /api/organizations/{org_id}/topology
Authorization: Bearer <token>

POST /api/organizations/{org_id}/topology/links
Authorization: Bearer <token>
Content-Type: application/json

{
  "source_device_id": "uuid-1",
  "target_device_id": "uuid-2",
  "link_type": "physical",
  "source_interface": "eth1",
  "target_interface": "eth2",
  "description": "Fiber uplink"
}
```

---

## Network Probes

```http
POST /api/organizations/{org_id}/probes
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Google DNS",
  "probe_type": "dns",
  "target": "8.8.8.8",
  "interval_seconds": 60,
  "timeout_seconds": 5
}

GET /api/organizations/{org_id}/probes/{probe_id}/results?limit=100
Authorization: Bearer <token>

GET /api/organizations/{org_id}/probes/{probe_id}/statistics?window_minutes=60
Authorization: Bearer <token>
```

---

## Health Check

```http
GET /health
```

Response:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "storage": "ok",
  "database": "ok",
  "active_organizations": 1,
  "monitoring_workers": 3
}
```

---

## Error Responses

### 400 Bad Request
```json
{
  "detail": "Invalid input: missing required field 'email'"
}
```

### 401 Unauthorized
```json
{
  "detail": "Invalid or expired token"
}
```

### 403 Forbidden
```json
{
  "detail": "Insufficient permissions for this organization"
}
```

### 404 Not Found
```json
{
  "detail": "Device not found"
}
```

### 409 Conflict
```json
{
  "detail": "Device with IP 192.168.1.1 already exists in this organization"
}
```

### 422 Unprocessable Entity
```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "Invalid email format",
      "type": "value_error.email"
    }
  ]
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

## Rate Limiting

| Endpoint | Limit |
|----------|-------|
| Login | 5/minute, 20/hour |
| API (general) | 100/minute, 1000/hour |
| Change requests | 10/minute |
| Notifications | 50/minute |

Headers:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1704067200
```

---

## Pagination

```http
GET /api/organizations/{org_id}/devices?limit=20&offset=40
```

Response includes:
```json
{
  "items": [...],
  "total": 150,
  "limit": 20,
  "offset": 40
}
```

---

## Filtering & Sorting

```http
GET /api/organizations/{org_id}/devices?status=online&vendor=MikroTik&sort=-created_at&search=router
```

Common parameters:
- `sort`: `field` or `-field` for descending
- `search`: full-text search on name, IP, hostname
- `status`: filter by status
- `vendor`: filter by vendor
- `category`: filter by asset category

---

## Webhooks

### Incoming Webhook (for external systems)
```http
POST /api/webhooks/alerts
Content-Type: application/json
X-Webhook-Signature: sha256=...

{
  "source": "external-system",
  "alert_type": "threshold_violation",
  "device_ip": "192.168.1.1",
  "metric": "cpu",
  "value": 95.5,
  "threshold": 90.0
}
```
