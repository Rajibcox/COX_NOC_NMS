# Network NOC Platform — RUN ME FIRST

## Initial Setup Steps

### 1. Verify Project Structure
Ensure all required directories and files exist:
```powershell
# From the project root directory
ls -la
# Should show: ARCHITECTURE.md, DATABASE_DESIGN.md, SECURITY_DESIGN.md,
# ADAPTER_SPECIFICATION.md, COMPATIBILITY_MATRIX.md, ENVIRONMENT_REPORT.md,
# IMPLEMENTATION_ROADMAP.md, PROJECT_STATUS.md, NEXT_TASK.md, CHANGELOG.md,
# DECISIONS.md, KNOWN_ISSUES.md, TASK_QUEUE.md, DEPLOYMENT_GUIDE.md

# Core directories should exist:
dir app/ core/ api/ database/ models/ schemas/ services/ adapters/
dir discovery/ monitoring/ incidents/ analytics/ notifications/ integrations/
dir security/ scheduler/ web/ config/ data/ database/ credentials/
dir uploads/ imports/ exports/ logs/ backups/ reports/ plugins/ documentation/
dir tests/ scripts/ deployment/
```

### 2. Install Python Dependencies
```powershell
# From the project root directory
pip install -r requirements.txt  # if requirements.txt exists
# OR install core dependencies directly:
pip install fastapi uvicorn[standard] sqlalchemy[asyncio] alembic passlib[argon2] python-jose[cryptography] pydantic[settings]
# Optional (install as needed):
pip install aiosmtplib python-telegram-bot aiohttp pillow openpyxl pandas
```

### 3. Configure Environment
```powershell
# Copy .env.example to .env
copy .env.example .env

# Edit .env with your preferred editor:
notepad .env
# Or:
code .env

# At minimum, change:
# - SECRET_KEY: generate a new secure key
# - Review DATABASE_URL (default: sqlite:///./data/noc.db is correct for initial setup)

# Save and close .env
```

### 4. Initialize the Database
```powershell
# Method 1: Automatic — on first run
python main.py  # application will create the database automatically

# Method 2: Manual — via Alembic
alembic upgrade head

# Method 3: Manual — via Python
python -c "from core.database import init_db; init_db()"
```

### 5. Start the Application
```powershell
# Start the FastAPI development server
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# Or run the main entry point
python main.py

# The dashboard will be available at:
#   http://127.0.0.1:8000
```

### 6. Access the Dashboard
- Open a web browser and navigate to: `http://127.0.0.1:8000`
- The first user to register becomes the **platform super administrator**.
- Log in with the credentials created during registration.

### 7. First-Time Login — Complete Initial Setup
After logging in, the super administrator should:

1. **Set up your organization** — Create your first organization through the web interface.
   - Organization name, description, and optional platform admin assignment.

2. **Configure hierarchy** — Add regions, sites, and networks as needed.
   - Go to: Organization Management → Hierarchy Management
   - Add hierarchy levels (Region, Site, Network) as needed for your deployment.
   - Not every organization needs to use every level.

3. **Add device credentials** — Add at least one set of credentials.
   - Go to: Credentials Management → Add Credential
   - Credential types: SNMP v2c community, SNMP v3 auth/privacy, SSH, RouterOS API token
   - Never store plaintext passwords in source code or Git-tracked files.

4. **Register your first device** — Manual registration or automatic discovery.
   - Manual: Go to: Device Management → Register Device
     - Provide: hostname, management IP, asset category (router/switch/olt), vendor, model, firmware version
     - Assign a credential from step 3
   - Automatic: Go to: Discovery → Network Discovery
     - Configure IP ranges or CIDR ranges to scan
     - Discovery will add devices in "Awaiting Approval" status
     - Approve devices through the web interface before they enter active monitoring.

5. **Set up monitoring policies** — Define polling intervals and thresholds.
   - Go to: Monitoring Policies → Create Policy
   - Configure: polling interval, enabled capabilities, threshold config (e.g., CPU warning/critical)
   - Assign the policy to devices.

6. **Configure notifications** — Set up alert delivery channels.
   - Go to: Notifications → Create Channel
   - Channel types: Telegram, Email/SMTP, Generic Webhook, Browser Dashboard
   - Configure per-organization policies, severity-based routing, cooldowns, deduplication.
   - Test each channel using the "Test notification" feature.

7. **Explore the dashboard** — View device health, incidents, and other monitoring data.
   - Device health summary, active incidents, recent alerts, topology overview.
   - Use search, filtering, sorting, and pagination across all resource lists.

### 8. Windows-Specific Notes
- **Automatic startup:** Create a Windows Task Scheduler entry to start the application at Windows startup:
  ```powershell
  $action = New-ScheduledTaskAction -Execute 'python.exe' -Arguments '-m uvicorn main:app --host 127.0.0.1 --port 8000'
  $trigger = New-ScheduledTaskTrigger -AtStartup
  Register-ScheduledTask -TaskName "NetworkNOC" -Action $action -Trigger $trigger -Description "Network NOC Platform — starts automatically at Windows startup"
  ```
- **Startup/Shutdown scripts:** Use START_NOC.bat and STOP_NOC.bat provided in the project root.
- **Backup and restore:** Use BACKUP_NOC.bat and RESTORE_NOC.bat (create these if not present; see DEPLOYMENT_GUIDE.md).
- **SSD portability:** The application's portable storage-location resolver will auto-detect the drive letter at startup. No configuration changes should be required when moving the SSD between Windows 11 computers.

### 9. Quick Reference — Exact PowerShell Commands

```powershell
# 1. Create project directory on SSD (example drive D:)
mkdir D:\NOC_Platform
cd D:\NOC_Platform

# 2. Copy project files (or git clone)
git clone https://github.com/your-org/noc-platform.git .
# Or: xcopy "C:\path\to\noc-platform\*" "." /E /I

# 3. Install dependencies
pip install fastapi uvicorn[standard] sqlalchemy[asyncio] alembic passlib[argon2] python-jose[cryptography] pydantic[settings]

# 4. Initialize directory structure (already done in Phase 0)
# Verify all directories exist: dir

# 5. Configure environment
copy .env.example .env
notepad .env  # change SECRET_KEY, review other settings

# 6. Initialize database
alembic upgrade head

# 7. Start application
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# 8. Access dashboard
# Open browser to: http://127.0.0.1:8000

# 9. First-time setup via web interface
# - Create organization
# - Configure hierarchy (regions, sites, networks)
# - Add device credentials
# - Register first device (manual or automatic discovery)
# - Set up monitoring policies
# - Configure notifications (Telegram, Email, Webhook)
# - Explore dashboard

# 10. (Optional) Set up Windows Task Scheduler auto-start
$action = New-ScheduledTaskAction -Execute 'python.exe' -Arguments '-m uvicorn main:app --host 127.0.0.1 --port 8000'
$trigger = New-ScheduledTaskTrigger -AtStartup
Register-ScheduledTask -TaskName "NetworkNOC" -Action $action -Trigger $trigger
```

### 10. Next Steps After Initial Setup
- Add more organizations (Platform → Organization Management → Create Organization)
- Add more devices (manual registration or automatic discovery with approval)
- Configure adapters for specific vendor devices (MikroTik, Huawei OLT, Cisco, etc.)
- Set up bulk import/export for devices, customers, reports
- Configure backup and restore procedures
- Review KNOWN_ISSUES.md for documented issues and workarounds
- Monitor TEST_RESULTS.md for test outcomes as development progresses

## Need Help?
- Review DEPLOYMENT_GUIDE.md for comprehensive deployment instructions.
- Check PROJECT_STATUS.md for current project status and next tasks.
- Review KNOWN_ISSUES.md for documented issues and resolutions.
- Consult SECURITY_DESIGN.md for security requirements and best practices.

---
Network NOC Platform — Phase 1 Initiation
Last updated: 2026-11-26
RUN_ME_FIRST.md is the first document to read before starting any implementation work.
