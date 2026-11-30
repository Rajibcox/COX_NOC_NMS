# Security Design — Phase 0

## 1. Authentication Design
- **Password hashing:** Argon2id (via `passlib` or `bcrypt` as fallback) — modern, memory-hard, resistant to GPU attacks.
- **Password policy:** Minimum 8 characters, recommended 12+; mix of uppercase, lowercase, numbers, symbols; rate-limited login attempts; account lockout after consecutive failures.
- **Session management:** 
  - Secure, HttpOnly, SameSite=Lax cookies for browser sessions.
  - JWT tokens for API access (short-lived access tokens + refresh token rotation).
  - Session expiration (24h default, configurable per organization).
  - Session invalidation on logout.
- **Login failure monitoring:** Track failed attempts per IP/organization; alert on brute-force patterns.
- **Multi-organization login:** User authenticates within their organization context; super-admins can select organization at login.

## 2. RBAC (Role-Based Access Control)
- **Role hierarchy:** System-defined roles with organization-specific assignments.
  - `platform_super_admin`: All permissions across all organizations.
  - `organization_admin`: Full control within their organization.
  - `noc_manager`: Manage incidents, notifications, monitoring policies.
  - `senior_network_engineer`: Device monitoring and management, change requests.
  - `network_engineer`: View monitoring, limited management actions.
  - `monitoring_operator`: View dashboard, acknowledge incidents, no configuration changes.
  - `read_only_viewer`: Read-only access to dashboards and reports.
- **Permission granularity:** Individual permissions like:
  - `device:monitor:view`, `device:monitor:edit`
  - `network:edit`, `network:view`
  - `incident:acknowledge`, `incident:resolve`, `incident:escalate`
  - `change:request`, `change:approve`, `change:execute`
  - `notification:configure`, `notification:test`
  - `helpdesk:import`, `helpdesk:view`
  - `report:generate`, `report:export`
- **Permission enforcement:** Middleware checks each request; backend validation never relies on frontend alone.
- **Two-person approval:** Configurable for "risky" operations (risk_classification >= "high"); requires two distinct users with appropriate roles to approve before execution.

## 3. Tenant Isolation
- **Database-level isolation:** Every tenant-owned table has `organization_id` column. Queries automatically filter by the authenticated user's organization context.
- **Never rely on frontend filtering** for security — backend always validates organization ownership.
- **Cross-tenant access prevention:** 
  - Direct object references (e.g., `/api/devices/{id}`) check that the device belongs to the user's organization.
  - If organization mismatch, return 403 Forbidden or 404 Not Found (never leak existence of records from other tenants).
- **Platform-level super admin:** Can view/edit all organizations, but this role is tightly controlled and audited.
- **Organization-level admins:** Cannot access other organizations' data without explicit cross-org permission (which is denied by default).

## 4. Credential Storage & Secret Management
- **Never hardcode secrets** in source code, configuration files, or database.
- **Encrypted credential storage:**
  - Credentials table stores `encrypted_secret_blob` (BLOB) and `key_identifier`.
  - Actual encryption/decryption happens in service layer using Fernet (cryptography library) or AWS KMS / HashiCorp Vault for larger deployments.
  - Encryption keys stored separately — never in the same location as the database.
  - Key rotation procedure documented.
- **Secret masking in logs:** Any credential-adjacent data in logs is automatically masked/redacted.
- **Environment variables:** `.env` file for non-sensitive config; sensitive values loaded from encrypted keystore at runtime.
- **Credential rotation:** Supported via web interface; old credentials remain valid until replaced; audit log tracks rotations.

## 5. API Security
- **Input validation:** All API endpoints use Pydantic models for request body validation; query parameters and path parameters validated.
- **Rate limiting:** Per-IP and per-organization rate limits; burst allowed but sustained excess triggers captcha/2FA or temporary lockout.
- **CSRF protection:** State-changing POST/PUT/DELETE endpoints protected via anti-CSRF tokens for browser-based operations.
- **HTTPS enforcement:** For any server/deployment beyond local use; localhost HTTP acceptable for development.
- **API error handling:** Generic error messages to clients; detailed errors logged server-side only; no stack traces exposed.
- **Tenant-aware API:** Every API endpoint either accepts `organization_id` or infers from authenticated user context.

## 6. File Upload Security
- **Upload validation:** File type MIME validation + extension check; maximum file size configurable per organization.
- **Virus scanning:** Optional ClamAV integration for uploaded files.
- **Stored outside web root:** Uploads directory not directly accessible via browser URL.
- **Scanned processing:** Files processed in isolated environment; no arbitrary code execution.
- **No executable scripts** allowed in upload directory.

## 7. Secure API Error Handling
- **Never expose** database schema, SQL queries, or internal system paths in error responses.
- **Sanitize** parameter values before including in error messages.
- **Log full details** server-side with structured logging (correlation IDs, request IDs).
- **Client receives:** `{"error": "error_type", "message": "User-friendly message"}` — no internal details.

## 8. SNMPv3 Security
- **Authentication:** Supported — MD5 or SHA authentication.
- **Privacy:** Supported — AES-128 or AES-192/256 privacy/protocol.
- **Credential separation:** Monitoring SNMP credentials stored separately from management credentials.
- **Never expose** SNMPv3 auth keys or privacy passwords in browser responses or logs.
- **Fall back to v2c** when v3 is not supported or configured, with clear indication in device profile.

## 9. Session & Login Security
- **Session regeneration:** New session ID issued on login to prevent session fixation.
- **Concurrent session limit:** Configurable maximum active sessions per user.
- **Login history:** Track successful/failed logins with IP, user agent, timestamp.
- **Expired session cleanup:** Background job removes stale sessions.
- **Password recovery:** Token-based reset with expiration; tokens stored hashed; email verification if available.

## 10. Audit Logging (Comprehensive)
- **Every user action** that modifies state is logged: device creation/edition, policy changes, credential rotations, permission changes, configuration changes, login events, logout events.
- **Before/after state** captured where applicable (JSON changes field).
- **IP address and user agent** captured for each audit entry.
- **Immutable audit log:** Once written, records cannot be modified or deleted (append-only).
- **Retention:** Configurable retention period (e.g., 1 year minimum, adjustable per organization).
- **Alert on suspicious activity:** Failed logins, privilege escalation attempts, cross-tenant access attempts trigger alerts.

## 11. Secure Deployment Checklist
- [ ] HTTPS/TLS configured for any external access
- [ ] No hardcoded passwords or tokens in source code or config
- [ ] Argon2id/bcrypt password hashing enabled
- [ ] RBAC implemented with granular permissions
- [ ] Tenant isolation validated in backend for all data access
- [ ] Credentials encrypted at rest
- [ ] Rate limiting enabled
- [ ] CSRF protection for state-changing endpoints
- [ ] Audit logging enabled and retention configured
- [ ] Input validation on all API endpoints
- [ ] File upload validation and scanning
- [ ] Session management with expiration and regeneration
- [ ] SNMPv3 appropriate auth/privacy when configured
- [ ] No open management APIs without secure access layer