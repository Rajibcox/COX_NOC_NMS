# Security and Code Quality Report — COX NOC/NMS

---

## 1. Critical Security Findings

### S-1 (CRITICAL): Authentication & Tenant Isolation Non-Functional
- **Location:** `core/middleware.py`, `main.py`
- **Issue:** `TenantIsolationMiddleware.app` is `pass` (no-op) and `get_organization_filter` unconditionally returns `{"organization_id": "platform_super_admin", "role": "platform_super_admin"}`. There is no JWT validation, no password verification, and no tenant filtering.
- **Impact:** Any caller reaching future endpoints would either crash middleware or bypass authentication/tenant isolation entirely.

### S-2 (CRITICAL): Broken `SECRET_KEY` and `ALGORITHM` in `.env`
- **Location:** `.env` L9–10, `core/config.py`
- **Issue:** `.env` sets `SECRET_KEY="$(python3 -c "import secrets; print(secrets.token_hex(32))")"`. Because `core/config.py` parses `.env` manually without shell expansion, `SECRET_KEY` becomes a literal, predictable command string. Additionally, `ALGORITHM="argon2id"` is a password-hashing algorithm, not a JWT signing algorithm (`HS256`/`EdDSA`).
- **Impact:** Predictable cryptographic secret if used for JWT signing or encryption.

### S-3 (HIGH): Plaintext/Placeholder Credential Handling & Hardcoded SNMP Community
- **Location:** `app/models/credential.py` L114, `monitoring/adapters/snmp.py` L224
- **Issue:** `Credential` has no encryption/decryption service (only a placeholder string). `SNMPAdapter._snmp_get` hardcodes `community = "public"` instead of reading from decrypted device credentials.
- **Impact:** Cannot authenticate to production SNMP devices with custom communities or SNMPv3; risk of unencrypted secret storage if misused.

### S-4 (HIGH): Insecure CORS Configuration
- **Location:** `main.py` L38–44
- **Issue:** `CORSMiddleware` is configured with `allow_origins=["*"]` AND `allow_credentials=True`.
- **Impact:** Violates browser CORS specification and weakens cross-origin protections.

### S-5 (HIGH): Disabled TLS Certificate Verification in MikroTik API Adapter
- **Location:** `monitoring/adapters/mikrotik/api_adapter.py` L39–43
- **Issue:** `ssl_context.check_hostname = False` and `ssl_context.verify_mode = ssl.CERT_NONE` unconditionally.
- **Impact:** Vulnerable to MITM attacks on RouterOS SSL connections; should be configurable per-device with a secure default or pinned fingerprint option.

### S-6 (MEDIUM): Non-Persistent Emergency Kill Switch & Broken Two-Person Approval
- **Location:** `change_management/engine.py` L89–105, L467–492; `app/models/change_request.py` L141
- **Issue:**
  1. `_global_kill_switch` is a module-level Python boolean—restarting the process silently resets the kill switch to `False`.
  2. `ChangeManagementEngine.approve_change` passes `cr.requested_by_id` instead of `approver_id` to `cr.approve(...)`!
  3. `ChangeRequest.approve` sets `self.two_person_approver_id = "approved"  # placeholder` instead of the second approver's UUID.
- **Impact:** Self-approval or missing second-approver audit identity; kill switch state lost on restart.

### S-7 (MEDIUM): Missing Input Validation, Rate Limiting, and CSRF Protection
- **Location:** `main.py`, `api/` (empty)
- **Issue:** No rate limiting (`slowapi` or custom middleware), no CSRF token validation for browser cookie/form flows, and no Pydantic request schemas exist yet.

---

## 2. Code Quality & Runtime Defect Findings

### Q-1 (HIGH): Blocking I/O Inside `async def` Coroutines
- **Location:** `monitoring/adapters/snmp.py` (`_snmp_get` uses blocking `socket.recvfrom` + `time.sleep(0.5)`), `monitoring/adapters/icmp.py` (`get_ping` uses `time.sleep(0.5)` + `subprocess.run`).
- **Impact:** Blocks the FastAPI/PollingWorker asyncio event loop during timeouts/retries, freezing the dashboard and other device polls.

### Q-2 (HIGH): `asyncio.run()` Inside Async Context & Dropped Parameters in `NotificationEngine`
- **Location:** `notifications/engine.py` L232, L268–278, L656
- **Issue:** `test_channel` calls `asyncio.run(...)` (raises `RuntimeError` inside FastAPI's running event loop). `send_notification` ignores its `subject`, `incident_id`, and `metadata` parameters and hardcodes `subject=""`, `incident_id=None`, `metadata={"auto_routed": True}`.

### Q-3 (HIGH): Method Name Mismatch Between `AnalyticsEngine` and `IncidentEngine`
- **Location:** `analytics/engine.py` L309 vs `incidents/engine.py`
- **Issue:** `AnalyticsEngine.generate_incident_report` calls `self._incidents_engine.get_incidents_in_period(start, end)`, which does not exist on `IncidentEngine`.

### Q-4 (MEDIUM): `core/config.py` Path & `.env` Resolution Bugs
- **Location:** `core/config.py` L22–28, L106–119
- **Issue:** `resolve_project_root()` checks `Path(__file__).resolve().parent` (`core/`), not `core/..`. `get_env_path()` checks `config/.env` instead of `./.env`. `get_db_path()` points to `database/noc.db` while `.env` and `.bat` scripts point to `data/noc.db`.

### Q-5 (MEDIUM): `uvicorn.run(app, ..., reload=True)` Bug in `main.py`
- **Location:** `main.py` L76
- **Issue:** Passing the `app` object with `reload=True` fails in Uvicorn (requires `"main:app"` string).

### Q-6 (MEDIUM): Duplicate Definitions & Deprecated `datetime.utcnow()`
- **Location:** `core/logging.py` (duplicate `set_correlation_id`, `get_correlation_id`, `clear_correlation_id`, `set_log_dir`, `get_log_dir`), and `datetime.utcnow()` across 15+ files (deprecated in Python 3.12+/3.13).

### Q-7 (LOW): HTML/CSS Typos in Templates
- **Location:** `web/templates/login.html` L106 (stray closing `</form>`), `web/templates/dashboard.html` L8 (`box-sizing: border-border` instead of `border-box`).

### Q-8 (LOW): `BACKUP_NOC.bat` Uses Deprecated `wmic`
- **Location:** `BACKUP_NOC.bat` L13
- **Issue:** `wmic` is removed/optional in newer Windows 11 builds; should use PowerShell `Get-Date -Format "yyyy-MM-dd_HH-mm-ss"`.
