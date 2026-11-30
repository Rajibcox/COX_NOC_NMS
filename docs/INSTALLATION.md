# Network NOC Platform - Installation Guide

## Prerequisites

### Hardware
- External portable SSD (minimum 80 GB free space, recommended 120 GB+)
- Windows 11 computer (Home, Pro, or Enterprise)
- 8 GB RAM minimum (16 GB recommended for production)
- 2 CPU cores minimum (4+ recommended)

### Software
- Python 3.10+ (3.13 recommended)
- Git (optional, for version control)

## Installation Steps

### 1. Prepare External SSD
1. Connect external SSD to Windows computer
2. Note the drive letter assigned (e.g., `D:`, `E:`, `N:`)
3. Create project directory on SSD:
   ```powershell
   mkdir D:\NOC_Platform
   cd D:\NOC_Platform
   ```

### 2. Obtain Project Files
**Option A: Git Clone (Recommended)**
```powershell
git clone https://github.com/your-org/noc-platform.git .
```

**Option B: Copy from Source**
```powershell
xcopy "C:\path\to\source\noc-platform\*" "." /E /I
```

### 3. Install Python Dependencies
```powershell
# Core dependencies
pip install -r requirements.txt

# Optional dependencies (install as needed)
pip install fpdf2 openpyxl aiosmtplib python-telegram-bot aiohttp pandas
```

### 4. Configure Environment
```powershell
# Copy example environment file
copy .env.example .env

# Edit .env with your settings
notepad .env
```

**Minimum required changes in `.env`:**
- `SECRET_KEY` - Generate a secure key:
  ```powershell
  python -c "import secrets; print(secrets.token_hex(32))"
  ```

### 5. Initialize Database
```powershell
# Option 1: Automatic (on first run)
python scripts/start_noc.py

# Option 2: Manual
alembic upgrade head
```

### 6. Start Application
```powershell
# Development mode (with auto-reload)
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# Production mode
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### 7. Access Dashboard
Open browser to: `http://127.0.0.1:8000`

**First user to register becomes Platform Super Administrator.**

## Windows Service Installation (Auto-start)

Run PowerShell as **Administrator**:

```powershell
# Install service
.\scripts\install_service.ps1 -ProjectPath "D:\NOC_Platform"

# Check status
Get-ScheduledTask -TaskName "NetworkNOC"

# Start manually
Start-ScheduledTask -TaskName "NetworkNOC"

# Uninstall
.\scripts\uninstall_service.ps1
```

## Using the Startup Scripts

| Script | Purpose |
|--------|---------|
| `START_NOC.bat` | Start NOC platform (creates venv, installs deps, initializes DB) |
| `STOP_NOC.bat` | Stop NOC platform gracefully |
| `BACKUP_NOC.bat` | Create full backup (DB, config, logs, credentials) |
| `RESTORE_NOC.bat` | Restore from backup |
| `CHECK_SYSTEM.bat` | System health check |

## First-time Configuration (Web Dashboard)

1. **Login** - Use credentials created during registration
2. **Create Organization** - Platform → Organizations → Create
3. **Configure Hierarchy** - Organization → Hierarchy → Add Region/Site/Network
4. **Add Credentials** - Credentials → Add → SNMP/RouterOS/SSH
4. **Register Devices** - Devices → Register (manual) or Discovery → Scan
5. **Set Monitoring Policies** - Monitoring → Policies → Create
6. **Configure Notifications** - Notifications → Channels → Add Telegram/Email/Webhook
7. **Import Helpdesk Data** - Helpdesk → Import → CSV/Excel

## Moving SSD to Another Computer

1. Stop NOC: `STOP_NOC.bat`
2. Safely eject SSD
3. Connect to new Windows 11 computer
3. Run `START_NOC.bat` - Application auto-detects new drive letter
4. Verify with `CHECK_SYSTEM.bat`

## Troubleshooting

### Database Locked
```powershell
# Ensure only one instance running
STOP_NOC.bat
# Check for leftover processes
taskkill /F /IM python.exe
```

### Database Corrupted
```powershell
# Restore from backup
RESTORE_NOC.bat
```

### Drive Letter Changed
- Application auto-detects project root
- Run `CHECK_SYSTEM.bat` to verify

### Python Dependencies Missing
```powershell
pip install -r requirements.txt
```

### Port 8000 in Use
```powershell
# Find and kill process
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Service Won't Start
```powershell
# Check task scheduler
Get-ScheduledTask -TaskName "NetworkNOC"
# Check event viewer for errors
eventvwr.msc
```

## Upgrading

```powershell
# 1. Stop application
STOP_NOC.bat

# 2. Backup
BACKUP_NOC.bat

# 3. Update code
git pull  # or copy new files

# 4. Update dependencies
pip install -r requirements.txt --upgrade

# 5. Run migrations
alembic upgrade head

# 6. Start
START_NOC.bat
```

## Directory Structure After Installation

```
D:\NOC_Platform\
├── app/                 # FastAPI application
├── core/                # Core infrastructure
├── monitoring/          # Monitoring engine
├── discovery/           # Network discovery
├── incidents/           # Incident engine
├── notifications/       # Notifications
├── helpdesk/            # Helpdesk import
├── analytics/           # Analytics engine
├── ai/                  # Optional AI
├── change_management/   # Change management
├── engineers/           # Engineer management
├── scripts/             # Startup scripts
├── deployment/          # Deployment configs
├── docs/                # Documentation
├── tests/               # Tests
├── data/                # SQLite database
├── logs/                # Structured logs
├── backups/             # Automated backups
├── credentials/         # Encrypted credentials
├── config/              # Configuration
├── .env                 # Environment config
├── START_NOC.bat        # Startup script
├── STOP_NOC.bat         # Shutdown script
├── BACKUP_NOC.bat       # Backup script
├── RESTORE_NOC.bat      # Restore script
├── CHECK_SYSTEM.bat     # Health check
└── README.md            # This file
```

## Next Steps

1. Read `docs/CONFIGURATION.md` for detailed configuration
2. Read `docs/API_REFERENCE.md` for API documentation
3. Read `docs/ADAPTER_DEVELOPMENT.md` for custom adapters
4. Read `docs/TROUBLESHOOTING.md` for common issues
