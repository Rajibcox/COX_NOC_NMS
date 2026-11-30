# Network NOC Platform - Troubleshooting Guide

## Quick Diagnostic

Run the system check:
```batch
CHECK_SYSTEM.bat
```

## Common Issues

### Application Won't Start

| Symptom | Cause | Solution |
|---------|-------|----------|
| "Python not found" | Python not in PATH | Install Python 3.10+, add to PATH |
| "Module not found" | Missing dependencies | `pip install -r requirements.txt` |
| "Database locked" | Multiple instances | `STOP_NOC.bat`, check for leftover processes |
| "Port 8000 in use" | Another process on 8000 | `netstat -ano \| findstr :8000` then `taskkill /PID <PID> /F` |
| "Permission denied" | No write access to data/ | Run as user with write permissions |

### Database Issues

| Symptom | Cause | Solution |
|---------|-------|----------|
| "Database locked" | Multiple processes | Ensure single instance; `STOP_NOC.bat` |
| "Database corrupted" | Disk error, crash | `RESTORE_NOC.bat` from latest backup |
| "No such table" | Migrations not run | `alembic upgrade head` |
| "Foreign key mismatch" | Schema mismatch | `alembic upgrade head` or restore |

### Device Monitoring Issues

| Symptom | Cause | Solution |
|---------|-------|----------|
| Device shows "unreachable" | Wrong IP/credentials | Verify IP, ping test, check credentials |
| "SNMP timeout" | Firewall/ACL | Allow UDP 161 from NOC IP |
| "Auth failed" | Wrong SNMP v3 params | Check auth/priv protocols, keys |
| No interface data | Wrong IF-MIB support | Check device supports IF-MIB |
| No PPPoE sessions | RouterOS API disabled | Enable API on MikroTik: `/ip service enable api` |

### Notification Issues

| Symptom | Cause | Solution |
|---------|-------|----------|
| No Telegram alerts | Wrong bot token/chat_id | Test with `test_channel` in UI |
| No email alerts | SMTP auth failed | Check SMTP host/port/user/pass |
| No webhook alerts | URL unreachable | Test with `curl -X POST <url>` |
| Duplicate alerts | Deduplication too short | Increase cooldown in channel config |
| Missing alerts | Severity filter | Check channel severity_filter |

### Helpdesk Import Issues

| Symptom | Cause | Solution |
|---------|-------|----------|
| "Parse error" | Wrong encoding | Save CSV as UTF-8 |
| "Column not found" | Wrong column mapping | Check mapping in import UI |
| "No matches" | Wrong identifiers | Verify customer_id, IP, MAC in database |
| "Low confidence" | Weak identifiers | Add more matching fields |

### Performance Issues

| Symptom | Cause | Solution |
|---------|-------|----------|
| High CPU usage | Too many devices/polling | Reduce `MAX_CONCURRENT_DEVICES`, increase intervals |
| High memory | Memory leak | Restart periodically; check for leaks |
| Slow dashboard | Large dataset | Add pagination, reduce time range |
| Slow queries | Missing indexes | Run `alembic upgrade head` for indexes |

### Backup/Restore Issues

| Symptom | Cause | Solution |
|---------|-------|----------|
| Backup fails | Disk full | Free space on SSD |
| Restore fails | Version mismatch | Use backup from same version |
| Backup incomplete | Files locked | Stop NOC before backup (`STOP_NOC.bat`) |

### Windows Service Issues

| Symptom | Cause | Solution |
|---------|-------|----------|
| Service won't start | Wrong Python path | Check `install_service.ps1` PythonPath |
| Service stops immediately | Script error | Check Task Scheduler history |
| Multiple instances | Duplicate task | `Unregister-ScheduledTask -TaskName "NetworkNOC"` |

## Log Analysis

### Log Locations
```
logs/
├── noc_org-<uuid>.log    # Per-organization logs
├── noc_<timestamp>.log   # General application logs
└── monitoring_<date>.log # Monitoring engine logs
```

### Common Log Patterns

```bash
# Search errors
grep "ERROR" logs/*.log

# Search specific device
grep "device-uuid" logs/*.log

# Search time range
grep "2026-01-15 10:" logs/*.log

# Monitor real-time
tail -f logs/noc_*.log
```

### Key Log Messages

| Message | Meaning | Action |
|---------|---------|--------|
| "Storage not accessible" | SSD disconnected | Check SSD connection |
| "Deduplication fingerprint" | Duplicate alert suppressed | Normal |
| "Cooldown active" | Alert suppressed by cooldown | Normal |
| "Maintenance suppression" | Device in maintenance | Normal |
| "Correlation found" | Alerts grouped | Normal |

## Debug Mode

Enable debug logging:
```ini
# In .env
DEBUG=True
LOG_LEVEL=DEBUG
```

Then restart:
```batch
STOP_NOC.bat
START_NOC.bat
```

## Health Check Endpoints

```bash
# Application health
curl http://127.0.0.1:8000/health

# Metrics (if enabled)
curl http://127.0.0.1:8000/metrics

# Specific org health
curl -H "Authorization: Bearer <token>" http://127.0.0.1:8000/api/orgs/<org_id>/health
```

## Getting Help

1. Run `CHECK_SYSTEM.bat` and share output
2. Check `logs/` for error details
3. Enable DEBUG mode and reproduce
4. Check GitHub Issues for known bugs
5. Contact support with:
   - `CHECK_SYSTEM.bat` output
   - Relevant log excerpts
   - Steps to reproduce
   - Environment details (OS, Python version, SSD type)
