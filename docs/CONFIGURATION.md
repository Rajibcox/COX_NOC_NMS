# Network NOC Platform - Configuration Reference

## Environment Variables (.env)

### Project Configuration
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PROJECT_NAME` | No | "Network NOC Platform" | Display name for the platform |
| `PROJECT_ROOT` | No | Auto-detected | Absolute path to project root (for manual override) |

### Security
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECRET_KEY` | **Yes** | - | Argon2id-compatible secret key (generate with `python -c "import secrets; print(secrets.token_hex(32))"`) |
| `ALGORITHM` | No | `argon2id` | Password hashing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `1440` | JWT access token expiry (minutes) |

### Database
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | No | `sqlite:///./data/noc.db` | SQLAlchemy connection string (relative to project root) |

### Application
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `HOST` | No | `127.0.0.1` | Bind address for web server |
| `PORT` | No | `8000` | Port for web server |
| `DEBUG` | No | `False` | Enable debug mode (development only) |

### Monitoring
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DEFAULT_POLLING_INTERVAL` | No | `60` | Default device polling interval (seconds) |
| `MAX_CONCURRENT_DEVICES` | No | `10` | Maximum devices polled simultaneously |

### Notifications

#### Telegram
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | No | - | Telegram bot token from @BotFather |

#### Email (SMTP)
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SMTP_HOST` | No | - | SMTP server hostname |
| `SMTP_PORT` | No | `587` | SMTP server port |
| `SMTP_USER` | No | - | SMTP username |
| `SMTP_PASSWORD` | No | - | SMTP password (encrypted at runtime) |
| `SMTP_FROM_EMAIL` | No | - | From email address |

#### Webhook
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `WEBHOOK_URL` | No | - | Generic webhook URL for notifications |

### Security
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `RATE_LIMIT_DEFAULT` | No | `100/minute, 1000/hour` | Global rate limit |
| `RATE_LIMIT_ORGANIZATION` | No | - | Per-organization rate limit override |

### Internal (Auto-managed)
| Variable | Description |
|----------|-------------|
| `PROJECT_ROOT` | Auto-detected project root path (do not set unless auto-detection fails) |

## Channel Configuration (via Web UI)

### Telegram Channel
```json
{
  "bot_token": "123456:ABC-DEF...",
  "chat_id": "123456789"
}
```

### Email Channel
```json
{
  "smtp_host": "smtp.gmail.com",
  "smtp_port": 587,
  "smtp_user": "noc@example.com",
  "smtp_password": "encrypted_at_runtime",
  "from_email": "noc@example.com",
  "to_email": "admin@example.com"
}
```

### Webhook Channel
```json
{
  "url": "https://hooks.example.com/alert",
  "method": "POST",
  "headers": {
    "Authorization": "Bearer token",
    "Content-Type": "application/json"
  }
}
```

## Credential Configuration (Encrypted)

### SNMP v2c
```json
{
  "snmp_version": "2c",
  "community": "public",
  "port": 161
}
```

### SNMP v3
```json
{
  "snmp_version": "3",
  "username": "nocuser",
  "auth_protocol": "SHA",
  "auth_key": "encrypted",
  "priv_protocol": "AES",
  "priv_key": "encrypted",
  "port": 161
}
```

### RouterOS API
```json
{
  "username": "nocadmin",
  "password": "encrypted",
  "port": 8728,
  "use_ssl": false
}
```

### SSH
```json
{
  "username": "nocadmin",
  "password": "encrypted",
  "key_path": "/path/to/private_key",
  "port": 22
}
```

## Monitoring Policy Configuration

```json
{
  "polling_interval": 60,
  "enabled_capabilities": [
    "ping",
    "snmp",
    "cpu_monitoring",
    "memory_monitoring",
    "interface_monitoring",
    "interface_traffic",
    "interface_errors"
  ],
  "thresholds": {
    "cpu": {"warning": 80, "critical": 95},
    "memory": {"warning": 85, "critical": 95},
    "interface_utilization": {"warning": 80, "critical": 95},
    "interface_errors": {"warning": 10, "critical": 100}
  },
  "notification_channels": ["telegram", "email"]
}
```

## AI Configuration (Optional)

```json
{
  "enabled": false,
  "provider": "openai",
  "model": "gpt-4o-mini",
  "api_key": "encrypted",
  "temperature": 0.3,
  "max_tokens": 2000,
  "require_human_approval": true,
  "confidence_threshold": 0.7
}
```

## Backup Configuration

```json
{
  "enabled": true,
  "schedule": "0 2 * * *",  // Daily at 2 AM
  "retention_days": 30,
  "encrypt_secrets": true,
  "encryption_key_id": "key-001"
}
```

## Maintenance Window Configuration

```json
{
  "name": "Weekly Maintenance",
  "type": "recurring",
  "cron": "0 3 * * 0",  // Sundays at 3 AM
  "duration_hours": 4,
  "affected_devices": ["all"],
  "notify_before_hours": 24
}
```

## Rate Limiting

```json
{
  "default": "100/minute, 1000/hour",
  "login": "5/minute, 20/hour",
  "api": "1000/minute",
  "organization_overrides": {
    "org-uuid-1": "500/minute, 10000/hour"
  }
}
```

## Logging Configuration

```json
{
  "level": "INFO",
  "format": "json",
  "rotation": "daily",
  "retention_days": 30,
  "tenant_isolation": true
}
```
