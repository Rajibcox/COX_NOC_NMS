# Deployment Guide — Network NOC Platform

## 1. Prerequisites

### 1.1 Hardware
- External portable SSD (minimum 80 GB available space, recommended 120 GB+)
- Windows 11 computer (Home, Pro, or Enterprise)
- 8 GB RAM (minimum); 16 GB RAM recommended for multiple organizations

### 1.2 Software
- Python 3.13+ (target); Python 3.10+ (development/testing sandbox)
- pip (Python package manager)
- Windows PowerShell 5.1+ or Windows Terminal

### 1.3 Python Dependencies
Install the following packages before first run:

```powershell
# Core application
pip install fastapi uvicorn[standard] sqlalchemy[asyncio] alembic passlib[argon2] python-jose[cryptography] pydantic[settings]

# Optional dependencies (install as needed)
pip install aiosmtplib  # for email notifications
pip install python-telegram-bot  # for Telegram notifications
pip install aiohttp  # for webhook support
pip install pillow  # for image handling in reports
pip install openpyxl  # for Excel import/export
pip install pandas  # for data analysis and reports
```

### 1.4 Directory Setup
1. Obtain external SSD and connect to Windows 11 computer.
2. Create the project directory on the SSD:
   ```powershell
   mkdir D:\NOC_Platform  # or whatever drive letter the SSD receives
   ```
   **NOTE:** Never hardcode the drive letter in your work — the application resolves it dynamically. This is just for initial setup.

3. Navigate to the project directory:
   ```powershell
   cd D:\NOC_Platform
   ```

## 2. Application Installation

### 2.1 Clone or Copy Project Files
```powershell
# If using Git (recommended for version control)
git clone https://github.com/your-organization/noc-platform.git .

# Or copy project files to the SSD
xcopy "C:\path\to\local\noc-platform\*" "D:\NOC_Platform\" /E /I
```

### 2.2 Install Dependencies
```powershell
 pip install -r requirements.txt
```

### 2.3 Environment Configuration
1. Copy the example environment file:
   ```powershell
   copy .env.example .env
   ```

2. Edit `.env` with your preferred text editor (PowerShell `notepad .env` or any editor):
   ```ini
   # Project configuration
   PROJECT_NAME="Network NOC Platform"
   # Data directory is resolved relative to project root — do not set DATA_DIR normally
   # The portable storage resolver uses the project installation directory automatically.

   # Security
   SECRET_KEY="$(powershell -command \"[System.Text.Encoding]::UTF8.GetString([System.Security.Cryptography.MD5]::Create().ComputeHash([System.Text.Encoding]::UTF8.GetBytes((Get-Random -Minimum 100000 -Maximum 999999)))))""  # generate secure random key
   ALGORITHM="argon2id"
   ACCESS_TOKEN_EXPIRE_MINUTES=1440  # 24 hours

   # Database
   DATABASE_URL="sqlite:///./data/noc.db"  # relative to project root — do not change path scheme

   # Application
   HOST="127.0.0.1"
   PORT=8000
   DEBUG=False

   # Monitoring
   DEFAULT_POLLING_INTERVAL=60  # seconds
   MAX_CONCURRENT_DEVICES=10  # initial limit; increase as needed

   # Notification channels (configure after initial setup)
   # TELEGRAM_BOT_TOKEN= (set when enabling Telegram)
   # SMTP_HOST=smtp.example.com
   # SMTP_PORT=587
   # SMTP_USER=user@example.com
   # SMTP_PASSWORD=  # encrypted at runtime — never store plaintext in .env
   ```

### 2.4 Initialize Database
```powershell
# On first run, the application initializes the database automatically.
# Or manually initialize:
python -c "from core.database import init_db; init_db()"

# Or via Alembic:
alembic upgrade head
```

## 3. Running the Application

### 3.1 Start the Server
```powershell
# Method 1: Using uvicorn directly
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# Method 2: Using the project startup script (if available)
.\START_NOC.bat

# Method 3: Run the main application entry point
python main.py
```

### 3.2 Access the Dashboard
- Open a web browser and navigate to: `http://127.0.0.1:8000`
- The first user to register becomes the platform super administrator.
- Log in with the credentials created during registration.

### 3.3 Default First Steps After Login
1. **Set up your organization** — Create your first organization through the web interface.
2. **Configure hierarchy** — Add regions, sites, and networks as needed for your deployment.
3. **Add device credentials** — Go to Credentials management and add at least one set of credentials (SNMP v2c community, or SNMP v3 auth/privacy, or SSH/RoueterOS credentials).
4. **Register your first device** — Manual registration or automatic discovery (ICMP/SNMP).
5. **Set up monitoring policies** — Define polling intervals and threshold thresholds for your devices.
6. **Configure notifications** — Set up Telegram, email, or webhook channels for alerts.
7. **Explore the dashboard** — View device health, incidents, and other monitoring data.

## 4. Windows Startup Configuration

### 4.1 Automatic Startup via Windows Task Scheduler
The application can be configured to start automatically when Windows starts:

```powershell
# Create a Task Scheduler entry for the NOC application
$action = New-ScheduledTaskAction -Execute 'python.exe' -Arguments '-m uvicorn main:app --host 127.0.0.1 --port 8000'
$trigger = New-ScheduledTaskTrigger -AtStartup
Register-ScheduledTask -TaskName "NetworkNOC" -Action $action -Trigger $trigger -Description "Network NOC Platform — starts automatically at Windows startup"

# To disable automatic startup:
Unregister-ScheduledTask -TaskName "NetworkNOC" -Confirm
```

### 4.2 Startup Script (START_NOC.bat)
A batch script is provided for manual startup:
```batch
@echo off
cd /d "%~dp0"
echo Starting Network NOC Platform...
python -m uvicorn main:app --host 127.0.0.1 --port 8000
echo NOC Platform started. Dashboard available at http://127.0.0.1:8000
pause
```

### 4.3 Shutdown Script (STOP_NOC.bat)
```batch
@echo off
cd /d "%~dp0"
echo Stopping Network NOC Platform...
taskkill /F /IM python.exe /T 2>nul
echo NOC Platform stopped.
pause
```

### 4.4 Backup Script (BACKUP_NOC.bat)
```batch
@echo off
cd /d "%~dp0"
echo Creating NOC Platform backup...
powershell -Command "
$dbPath = Join-Path (Get-Location) 'data\noc.db'
$backupDir = Join-Path (Get-Location) 'backups'
if (-not (Test-Path $backupDir)) { mkdir $backupDir }
$timestamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$backupPath = Join-Path $backupDir \"noc_db_$timestamp.sql\"
sqlcmd -S localhost -d noc -o $backupPath 2>$null or :
# Fallback: raw SQLite dump if sqlcmd not available
if (Test-Path $dbPath) {
    python -c \"import sqlite3, shutil; src='data/noc.db'; dst='backups/noc_db_$(Get-Date -Format yyyyMMdd_HHmmss).db'; shutil.copy2(src, dst)\"
}
echo Backup created at $backupPath
"
echo Backup completed.
pause
```

### 4.5 Restore Script (RESTORE_NOC.bat)
```batch
@echo off
cd /d "%~dp0"
echo Restoring NOC Platform backup...
powershell -Command "
$backupDir = Join-Path (Get-Location) 'backups'
$backupFiles = Get-ChildItem -Path $backupDir -Filter '*.sql' -or -Filter '*.db' | Sort-Object -Property LastWriteTime -Descending
if (-not $backupFiles) { Write-Error 'No backup files found.' ; exit /b 1 }
$latestBackup = $backupFiles[0]
Write-Host 'Latest backup:' $latestBackup.FullName

# If SQL file: restore via sqlite3 or import
# If .db file: copy to data directory
$confirm = Read-Host 'Restore this backup? (Y/N)'
if ($confirm -match '[Yy]') {
    Copy-Item $latestBackup.FullName (Join-Path (Get-Location) 'data\noc.db') -Force
    Write-Host 'Restore completed. Please restart the application.' -ForegroundColor Green
} else {
    Write-Host 'Restore cancelled.' -ForegroundColor Yellow
}
"
pause
```

## 5. SSD Portability — Drive-Letter Change Recovery

### 5.1 Changing the Drive Letter
If you move the SSD to another Windows 11 computer and the drive letter changes (e.g., from N: to D:):

1. The application's portable storage-location resolver will automatically detect the new drive letter at startup.
2. No configuration changes should be required — all paths are resolved relative to the project installation directory.
3. If the application fails to find the data directory:
   - Check that the `data/` directory exists relative to the project root.
   - Verify the SSD is properly connected and recognized by Windows.
   - Re-run the application; the resolver will adjust.

### 5.2 Manual Configuration (if auto-detection fails)
If the automatic resolver cannot locate the data directory:
```powershell
# Edit .env to explicitly set the project root (not recommended, only as fallback)
# PROJECT_ROOT should be the absolute path to the directory containing this .env file
# PROJECT_ROOT="D:\NOC_Platform"

# Or re-run the initialization to reconfigure:
python -c "from core.path_resolver import resolve_project_root; resolve_project_root(force=True)"
```

### 5.3 Safe SSD Disconnection
1. Stop the application gracefully (use STOP_NOC.bat or Ctrl+C in the terminal).
2. Wait for all monitoring tasks to complete their current cycles.
3. Use Windows 'Safely Remove Hardware' to disconnect the SSD.
4. To reconnect: simply reattach the SSD; the application will recover automatically on next startup.

## 6. SSD Migration to Another Windows 11 Computer

### 6.1 Moving the SSD
To move the project to another Windows 11 computer:

1. Safely stop the application on the current computer.
2. Physically move the SSD to the new computer.
3. The application will automatically detect the new environment at startup.
4. No rebuilding required — all data, configuration, and settings remain on the SSD.
5. If the drive letter differs, the resolver adapts automatically (see Section 5).

### 6.2 Verification After Migration
After moving the SSD and starting the application:
- Dashboard opens successfully in browser.
- All organizations, devices, and configurations are preserved.
- Monitoring workers reconnect and resume (or are restarted if needed).
- No duplicate workers (single-instance locking prevents this).
- Database integrity verified (Alembic version checks, WAL mode consistency).

### 6.3 Known Migration Issues
- If custom Python packages are installed in site-packages on the original computer, they may not transfer. The application uses `requirements.txt`; reinstall packages on the new computer if needed.
- If the new computer has a different Python version (e.g., 3.11 vs 3.13), verify compatibility. The application targets Python 3.13 but runs on 3.10+.
- If SQLALCHEMY echo or other debug settings were customized in `.env`, review and adjust as needed for the new environment.

## 7. Backup and Restore Procedures

### 7.1 Manual Backup
```powershell
# Using the provided batch script:
.\BACKUP_NOC.bat

# Or manual steps:
1. Stop the application (.\STOP_NOC.bat or Ctrl+C)
2. Copy the database file:
   xcopy "data\noc.db" "backups\noc_db_$(Get-Date -Format yyyyMMdd).db" /Y
3. Copy configuration files:
   xcopy ".env" "backups\" /Y
   xcopy "config/" "backups\config\" /E /I /Y  (if config directory exists)
4. Copy audit logs:
   xcopy "logs/" "backups\logs\" /E /I /Y
5. Optionally encrypt the backup (see encryption section below)
```

### 7.2 Scheduled Backup
- Configure a Windows Task Scheduler task to run `BACKUP_NOC.bat` daily/weekly.
- Or use the application's internal scheduler (Phase 10+).
- Retention policy: configurable `retention_until` date on backup records in the database.

### 7.3 Backup Encryption
- Backups containing secrets (credentials) are encrypted using Fernet encryption.
- Encryption key is stored separately from the backup archive.
- Recovery key process: see the encryption key stored in `.env` or key management system.
- Never include plaintext passwords or tokens in backup archives.

### 7.4 Restore Verification
1. After restoring from backup, start the application.
2. Verify all organizations, devices, and configurations are present.
3. Test a monitoring cycle to ensure workers can collect metrics.
4. Check that audit logs are intact and not corrupted.
5. Verify the database is not locked and can be read/write.

### 7.5 Backup Retention
- Configure retention period per organization (e.g., 90 days minimum, 1 year configurable).
- Automated cleanup job removes backups older than `retention_until` date.
- Never overwrite the only good backup — the interface warns if a backup with the same name already exists.
- Maintain at least 3 recent manual backups before running automated cleanup.

## 8. Security Administration

### 8.1 Password Policy
- Minimum 8 characters (recommended 12+).
- Mix of uppercase, lowercase, numbers, and symbols.
- Rate-limited login attempts (5 failures → 30-minute lockout).
- Argon2id password hashing (configurable in `.env` or code).

### 8.2 Session Security
- Sessions expire after 24 hours (configurable via `ACCESS_TOKEN_EXPIRE_MINUTES` in `.env`).
- Session regeneration on login to prevent session fixation.
- Maximum concurrent sessions per user configurable (default: 3).
- Login history tracked (IP, user agent, timestamp, success/failure).

### 8.3 Audit Logging
- All state-changing actions are logged (device creation, policy changes, credential rotations, permission changes, login/logout).
- Before/after state captured in JSON `changes` field.
- IP address and user agent captured for each audit entry.
- Immutable append-only log (records cannot be modified or deleted).
- Retention: configurable (minimum 1 year recommended).

### 8.4 Rate Limiting
- Per-IP rate limits on API endpoints (100 requests/minute burst, 1000/hour sustained).
- Per-organization rate limits (configurable per organization).
- Excessive triggers captcha/2FA or temporary lockout.

### 8.5 SNMPv3 Security
- When SNMP v3 is configured, support appropriate authentication (MD5 or SHA) and privacy (AES-128 or AES-192/256) settings.
- Never expose SNMPv3 auth keys or privacy passwords in browser responses or logs.
- Fall back to v2c when v3 is not supported or configured, with clear indication in device profile.

### 8.6 API Error Handling
- Never expose database schema, SQL queries, or internal system paths in error responses.
- Client receives: `{"error": "error_type", "message": "User-friendly message"}` — no internal details.
- Full details logged server-side with structured logging and correlation IDs.

### 8.7 File Upload Security
- File type MIME validation + extension check.
- Maximum file size configurable per organization (default: 10 MB).
- Uploads stored outside web root — not directly accessible via browser URL.
- Virus scanning optional (ClamAV integration).
- No executable scripts allowed in upload directory.

## 9. Configuration Export/Import

### 9.1 Export Configuration
```powershell
# Via web interface: Settings → Configuration → Export
# Or via API:
curl -H "Authorization: Bearer <token>" -X GET http://127.0.0.1:8000/api/config/export > config_export.json
```

### 9.2 Import Configuration
```powershell
# Via web interface: Settings → Configuration → Import
# Or via API:
curl -H "Authorization: Bearer <token>" -X POST http://127.0.0.1:8000/api/config/import -F "file=@config_export.json"

# Import protects secrets — encrypted values are preserved; non-sensitive config is applied.
# Secrets are NOT decrypted during import; they remain encrypted with their original keys.
```

### 9.3 Secret Protection
- Secrets (passwords, tokens, API keys) are never exported in plaintext.
- During import, encrypted secrets retain their encryption; re-keying required if the new deployment uses different encryption keys.
- Always verify that the imported configuration applies correctly before relying on it.

## 10. Troubleshooting

### 10.1 Application Won't Start
- Check that all Python dependencies are installed (`pip list`).
- Verify the data directory exists (`ls data/`).
- Check for errors in the terminal/output; common issues: missing dependencies, database locked, path resolution failure.
- Review `.env` file for correct settings.

### 10.2 Database Locked or Corrupted
- Ensure only one instance of the application is running (single-instance locking).
- Check that no other process is accessing `data/noc.db`.
- Verify WAL mode: `python -c "import sqlite3; conn = sqlite3.connect('data/noc.db'); print(conn.execute('PRAGMA journal_mode').fetchone())"`.
- If corrupted: restore from latest backup (`RESTORE_NOC.bat`).
- Increase `busy_timeout` in `.env` if concurrent access is expected.

### 10.3 SSD Not Detected / Drive Letter Changed
- The portable storage resolver should auto-detect. If not:
  - Verify the SSD is connected and recognized by Windows.
  - Check `.env` — ensure `PROJECT_ROOT` is set correctly if automatic detection fails.
  - Re-run the application; the resolver re-evaluates at each startup.
- If the data directory path is wrong, the application will exit with a clear error message.

### 10.3 Monitoring Workers Not Connecting
- Verify device credentials are correctly configured (not expired, valid version).
- Check that the device responds to ICMP/SNMP/RouterOS API requests.
- Review monitoring logs (`logs/monitoring.log` or dashboard → monitoring status).
- Ensure the device is not in a maintenance window (`maintenance_windows` table).
- Check that the device's `status` is not set to `decommissioned` or `maintenance`.

### 10.4 Notifications Not Delivering
- Verify notification channel configuration (encrypted credentials are correct).
- Check `notification_history` table for delivery attempts and errors.
- Ensure network connectivity to notification endpoints (Telegram API, SMTP server, webhook URL).
- Review cooldown and deduplication settings — may be suppressing duplicate notifications.
- Test notification via the web interface (`Test notification` button).

### 10.5 Cross-Tenant Data Leak suspected
- This is a critical security issue. Immediately:
  1. Check the middleware organization_id filtering.
  2. Review recent API calls for organization context mismatches.
  3. Verify that every tenant-owned table has an `organization_id` column and it's populated.
  4. Check audit logs for unauthorized cross-org access events.
  5. If confirmed, revert recent changes and review the tenant isolation implementation.
  6. Refer to SECURITY_DESIGN.md for the expected implementation pattern.
- Test case: authenticate as Organization A user, attempt to access `/api/devices/{id}` where device belongs to Organization B — should return 403 Forbidden, not the device data.

## 11. Upgrade Procedure

### 11.1 In-Place Upgrade (same SSD, new version)
```powershell
1. Stop the application (\.STOP_NOC.bat or Ctrl+C)
2. Backup the database and configuration (BACKUP_NOC.bat)
3. Pull the latest version (git pull or copy new files)
4. Install updated dependencies: pip install -r requirements.txt (may need to upgrade some packages)
5. Run migrations: alembic upgrade head  (new migration scripts may be present)
6. Start the application: python -m uvicorn main:app --host 127.0.0.1 --port 8000
7. Verify all data is intact and functional
```

### 11.2 SSD Migration with Version Upgrade
```powershell
1. Follow SSD migration steps (Section 6: move SSD to new computer)
2. Install the new version on the new computer
3. Follow in-place upgrade steps (above) on the new computer
4. Verify all data carries over successfully
```

### 11.3 Rollback Procedure
```powershell
1. If something goes wrong after upgrade: 
2. Restore from the backup created before the upgrade (BACKUP_NOC.bat)
3. Start the application with the previous version
4. Verify data integrity
5. If the backup also has issues, consult KNOWN_ISSUES.md for documented workarounds
```

## 12. Release Notes Summary

### v0.1.0 — Initial Release (2026-11-26)
- Phase 0 complete: Architecture, database design, security, adapter specifications, compatibility matrix documented.
- Project control files initialized: PROJECT_STATUS.md, NEXT_TASK.md, CHANGELOG.md, DECISIONS.md, KNOWN_ISSUES.md, TASK_QUEUE.md, DEPLOYMENT_GUIDE.md.
- Modular monolith architecture with SQLite portable deployment.
- Modular adapter/plugin framework for vendor-specific adapters (16 target adapters defined).
- RBAC with 7 roles and granular permissions.
- Tenant isolation at database and query level.
- Asyncio-based monitoring engine design.
- Notification engine design (Telegram, Email, Webhook, Browser).
- Helpdesk CSV/Excel import framework.
- 13-phase implementation roadmap from Phase 0 through Phase 13.

### Upgrading from v0.1.0
- Follow the upgrade procedure in Section 11.
- Backup before upgrading.
- Review KNOWN_ISSUES.md for any unresolved issues.
- Check DEPLOYMENT_GUIDE.md for any environment-specific notes for the new version.