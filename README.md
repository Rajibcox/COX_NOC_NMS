# Network NOC Platform

A configurable, portable Network Management System (NMS) and Network Operations Center (NOC) platform for ISPs, enterprises, and multi-branch organizations.

## Features

- **Multi-tenant Architecture**: Support for multiple organizations with strict isolation
- **Device Monitoring**: SNMP, ICMP, RouterOS API, SSH for routers, switches, OLTs, firewalls
- **Customer Visibility**: PPPoE, DHCP, IP/MAC correlation, office-wise statistics
- **Incident Management**: Full lifecycle, deduplication, correlation, root cause analysis
- **Change Management**: Controlled operations with approval workflows
- **Notifications**: Telegram, Email, Webhook, Browser dashboard
- **Helpdesk Integration**: CSV/Excel import with customer correlation
- **Analytics & Reports**: Device health, bandwidth, customer stats, incidents, SLA
- **Optional AI**: Explain failures, summarize incidents, recommend troubleshooting
- **Portable**: Runs from external SSD, survives drive-letter changes

## Quick Start (Windows)

```batch
# 1. Clone or copy project to external SSD
git clone https://github.com/your-org/noc-platform.git D:\NOC_Platform
cd D:\NOC_Platform

# 2. Run the startup script (creates venv, installs deps, initializes DB)
START_NOC.bat

# 3. Open dashboard
# http://127.0.0.1:8000
```

## First-time Setup

1. **Register** - First user becomes platform super-admin
2. **Create Organization** - Your ISP/enterprise organization
3. **Configure Hierarchy** - Regions → Sites → Networks → Racks
4. **Add Credentials** - SNMP communities, RouterOS API tokens, SSH keys
5. **Register Devices** - Manual or automatic discovery with approval
6. **Set Monitoring Policies** - Polling intervals, thresholds
7. **Configure Notifications** - Telegram, Email, Webhook channels
8. **Import Helpdesk Data** - CSV/Excel import with customer matching

## Windows Service Installation (Run as Administrator)

```powershell
# Install as Windows startup service
.\scripts\install_service.ps1 -ProjectPath "D:\NOC_Platform"

# Uninstall
.\scripts\uninstall_service.ps1
```

## Backup & Restore

```batch
# Manual backup
BACKUP_NOC.bat

# Restore from backup
RESTORE_NOC.bat
```

## System Health Check

```batch
CHECK_SYSTEM.bat
```

## Architecture

```
CXB_NMS_NOC/
├── app/                 # FastAPI application
│   ├── api/             # REST API endpoints
│   ├── models/          # SQLAlchemy models
│   └── schemas/         # Pydantic schemas
├── core/                # Core infrastructure
│   ├── config.py        # Portable config & path resolver
│   ├── logging.py       # Structured logging with correlation IDs
│   ├── database.py      # SQLAlchemy async engine
│   └── security.py      # Auth, RBAC, tenant isolation
├── monitoring/          # Monitoring engine
│   ├── adapters/        # SNMP, ICMP, RouterOS, SSH
│   ├── workers/         # Async polling workers
│   └── metrics/         # Metric storage
├── discovery/           # Network discovery & approval
├── incidents/           # Incident engine with correlation
├── notifications/       # Multi-channel notifications
├── helpdesk/            # CSV/Excel import engine
├── analytics/           # Reports & scheduled reports
├── ai/                  # Optional AI module
├── change_management/   # Change requests & network ops
├── engineers/           # Engineer management
├── scripts/             # Startup, service, backup scripts
├── deployment/          # Deployment configs
├── docs/                # Documentation
├── tests/               # Test suite
├── data/                # SQLite database (portable)
├── logs/                # Structured logs
├── backups/             # Automated backups
├── credentials/         # Encrypted credentials
├── config/              # Configuration files
├── requirements.txt     # Python dependencies
├── .env.example         # Environment template
├── START_NOC.bat        # Windows startup
├── STOP_NOC.bat         # Windows shutdown
├── BACKUP_NOC.bat       # Backup script
├── RESTORE_NOC.bat      # Restore script
├── CHECK_SYSTEM.bat     # Health check
└── README.md            # This file
```

## Key Design Principles

1. **Portable** - All paths relative to project root, survives drive-letter changes
2. **Multi-tenant** - Strict organization isolation at database level
3. **Read-only default** - No automatic network modifications
4. **Approval workflows** - Discovery and changes require explicit approval
5. **Audit everything** - All actions logged with before/after state
6. **Security first** - Encrypted credentials, RBAC, tenant isolation
7. **AI optional** - Core monitoring works without AI
7. **Vendor-neutral** - Adapter framework for any vendor

## Supported Vendors

| Vendor | Router | Switch | OLT | Wi-Fi |
|--------|--------|--------|-----|-------|
| MikroTik | ✅ API/SNMP | ✅ API/SNMP | | ✅ |
| Cisco | | ✅ SNMP | | |
| Huawei | | ✅ SNMP | ✅ SNMP | |
| VSOL | | | ✅ SNMP* | |
| BDCOM | | | ✅ SNMP* | |
| D-Link | | ✅ SNMP* | | |
| Ruijie | | ✅ SNMP* | | |
| TP-Link | | ✅ SNMP* | | |
| Generic | ✅ SNMP | ✅ SNMP | ✅ SNMP | |

* = Requires validated MIB files

## Security

- Argon2id password hashing
- JWT tokens with refresh rotation
- Encrypted credential storage (Fernet)
- RBAC with 7 roles
- Tenant isolation at database level
- Rate limiting & CSRF protection
- Audit logging with before/after state
- Emergency kill switch for network operations

## License

Proprietary - Internal use only

## Support

See `docs/` for detailed documentation:
- Installation Guide
- Configuration Reference
- API Documentation
- Adapter Development Guide
- Troubleshooting
