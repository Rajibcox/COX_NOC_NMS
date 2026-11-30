# Network NOC Platform - Deployment Guide

## Deployment Options

### 1. Portable SSD Deployment (Recommended)
Best for: ISPs, field teams, multi-site organizations

**Advantages:**
- Runs directly from external SSD
- Survives drive-letter changes
- No installation on host computer
- Move between computers instantly

**Requirements:**
- External SSD (80 GB+ free, 120 GB+ recommended)
- Windows 11 on target computers
- Python 3.10+ on each computer

### 2. Windows Service Deployment
Best for: Dedicated NOC servers, always-on monitoring

**Advantages:**
- Auto-starts at Windows boot
- Runs in background
- Automatic restart on failure

### 3. Docker Deployment (Future)
Best for: Cloud deployment, container orchestration

## Portable SSD Deployment (Production)

### Step 1: Prepare SSD
1. Format SSD as NTFS
2. Label drive: `NOC_PLATFORM`
3. Ensure 80 GB+ free space

### Step 2: Deploy to SSD
```powershell
# On build/prep computer
git clone https://github.com/your-org/noc-platform.git D:\NOC_Platform
cd D:\NOC_Platform

# Install dependencies
pip install -r requirements.txt

# Configure
copy .env.example .env
notepad .env  # Set SECRET_KEY, etc.

# Initialize
alembic upgrade head

# Test
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### Step 3: Install as Service (Target Computers)
On each target Windows 11 computer (Run as Administrator):

```powershell
# Copy project to local SSD or run from external
# Option A: Copy to local
xcopy E:\NOC_Platform C:\NOC_Platform /E /I

# Option B: Run from external (E: = SSD)
# No copy needed

# Install service
.\scripts\install_service.ps1 -ProjectPath "C:\NOC_Platform"
# OR for external SSD:
.\scripts\install_service.ps1 -ProjectPath "E:\NOC_Platform"
```

### Step 3: Configure on Each Computer
1. Run `CHECK_SYSTEM.bat` to verify
2. Open dashboard: `http://127.0.0.1:8000`
3. Configure organization, devices, credentials

## Multi-Computer Deployment

### Architecture Options

#### Option A: Single SSD, Multiple Computers (Sequential)
- Move SSD between computers
- Only one active at a time
- Simplest but no concurrent monitoring

#### Option B: One SSD per Computer (Recommended)
- Each computer has its own SSD
- Independent monitoring
- Sync configuration via backup/restore or Git

#### Option C: Central SSD + Agents (Future)
- Central server on SSD
- Lightweight agents on remote sites
- Agents report to central

## Configuration Synchronization

### Option 1: Git Sync (Recommended)
```powershell
# On each computer
cd C:\NOC_Platform
git pull origin main
pip install -r requirements.txt --upgrade
alembic upgrade head
```

#### Option 2: Backup/Restore Sync
```powershell
# Primary: Create backup
BACKUP_NOC.bat

# Secondary: Copy backup folder, restore
copy E:\NOC_Platform\backups\backup_2026-01-15_14-30-00 C:\NOC_Platform\backups\
RESTORE_NOC.bat
```

#### Option 3: Configuration Export/Import
1. Primary: Dashboard → Settings → Export Configuration
2. Copy JSON to secondary
3. Secondary: Dashboard → Settings → Import Configuration

## Network Configuration

### Firewall Rules (Windows)
```powershell
# Allow inbound on port 8000 (dashboard)
New-NetFirewallRule -DisplayName "NOC Dashboard" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow

# Allow outbound for monitoring
New-NetFirewallRule -DisplayName "NOC Monitoring Outbound" -Direction Outbound -Action Allow -Program "C:\NOC_Platform\venv\Scripts\python.exe"
```

### Network Access
- Dashboard: `http://<computer-ip>:8000` (local only by default)
- For LAN access: Change `HOST=0.0.0.0` in `.env`
- For remote: Use VPN or SSH tunnel

## SSL/TLS Configuration (Production)

### Self-signed Certificate (Development)
```powershell
# Generate
openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes

# Configure in .env
# SSL_CERTFILE=cert.pem
# SSL_KEYFILE=key.pem
```

### Production (Let's Encrypt)
```bash
# On Linux reverse proxy
certbot --nginx -d noc.yourdomain.com
```

## High Availability

### Active-Passive (Two Computers)
1. Primary: Active monitoring
2. Secondary: Standby with synced config
3. Failover: Manual or scripted

```powershell
# Failover script (run on secondary)
# 1. Stop primary (if accessible)
# 2. Sync latest config
git pull
# 3. Start secondary
START_NOC.bat
```

### Shared SSD (Not Recommended)
- Single SSD, two computers
- Only one active at a time
- Manual failover

## Monitoring the Monitor

### Health Checks
- `GET /health` - Application health
- `GET /metrics` - Prometheus metrics (future)
- `CHECK_SYSTEM.bat` - Full system check

### Log Monitoring
```powershell
# Tail logs
Get-Content logs\noc_*.log -Wait -Tail 50

# Search errors
Select-String "ERROR" logs\*.log
```

### Alerting on Monitor Failure
- External uptime monitor (UptimeRobot, Pingdom)
- Check `GET /health` every 5 minutes
- Alert if down > 2 minutes

## Backup Strategy

### Automated (Daily at 2 AM)
- Configured in `.env`: `BACKUP_SCHEDULE=0 2 * * *`
- Runs `BACKUP_NOC.bat` via Task Scheduler

### Manual
```powershell
BACKUP_NOC.bat
```

### Retention
- Default: 30 days
- Configure in `.env`: `BACKUP_RETENTION_DAYS=30`

### Off-site Backup
```powershell
# Copy to network share
xcopy backups \\fileserver\noc-backups\ /E /Y

# Or cloud
rclone copy backups remote:noc-backups/
```

## Rollback Procedure

### Application Rollback
```powershell
# 1. Stop
STOP_NOC.bat

# 2. Restore code
git checkout <previous-tag>
# OR restore from backup
xcopy backup_folder\* . /E /Y

# 5. Restart
START_NOC.bat
```

### Database Rollback
```powershell
# 1. Stop application
STOP_NOC.bat

# 2. Restore database
RESTORE_NOC.bat

# 3. Verify
CHECK_SYSTEM.bat

# 4. Start
START_NOC.bat
```

## Scaling Considerations

### Device Limits
- SQLite: ~100 devices comfortable
- PostgreSQL: 1000+ devices
- Horizontal: Multiple NOC instances

### Performance Tuning
```ini
# SQLite optimizations (in code)
PRAGMA journal_mode=WAL
PRAGMA synchronous=NORMAL
PRAGMA cache_size=-32768  # 32 MB
PRAGMA temp_store=MEMORY
```

### Resource Limits
```powershell
# Limit memory (if needed)
$env:NODE_OPTIONS="--max-old-space-size=1024"
```

## Security Checklist

- [ ] Strong `SECRET_KEY` generated
- [ ] `.env` not in Git
- [ ] Credentials encrypted
- [ ] Firewall rules configured
- [ ] SSL/TLS for remote access
- [ ] Strong passwords for all accounts
- [ ] 2FA enabled for admin accounts
- [ ] Backup encryption enabled
- [ ] Off-site backups configured
- [ ] Firewall rules minimal
- [ ] Non-admin service account
- [ ] Audit logging enabled

## Disaster Recovery

### RTO/RPO Targets
| Scenario | RTO | RPO |
|----------|-----|-----|
| Application crash | < 5 min | 0 |
| Database corruption | < 30 min | < 24 hrs |
| Hardware failure | < 1 hour | < 24 hrs |
| Site loss | < 4 hours | < 24 hrs |

### Recovery Steps
1. Assess damage
2. Stop affected services
3. Restore from latest good backup
4. Verify data integrity
4. Restart services
5. Verify functionality
6. Document incident
