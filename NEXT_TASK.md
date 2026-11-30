# Next Task — Phase 1: Project Foundation

## Current Focus
Initialize the project structure and configuration system for the configurable Network NOC platform.

## Phase 1 Tasks (in execution order)

### Task 1.1: Project Directory Structure
- Create base directory layout matching ARCHITECTURE.md suggestions
- Establish `app/`, `core/`, `api/`, `database/`, `models/`, `schemas/`, `services/`, `adapters/`, `discovery/`, `monitoring/`, `incidents/`, `analytics/`, `notifications/`, `integrations/`, `security/`, `scheduler/`, `web/`, `config/`, `data/`, `database/`, `credentials/`, `uploads/`, `imports/`, `exports/`, `logs/`, `backups/`, `reports/`, `plugins/`, `documentation/`, `tests/`, `scripts/`, `deployment/` folders under the project root
- Create initial `.env.example` file
- Create `RUN_ME_FIRST.md` with startup instructions

### Task 1.2: Configuration System
- Implement portable storage-location resolver
  - Detect project installation directory at startup
  - Resolve configured data directory relative to project root
  - Support changed drive letter (Windows)
  - Validate storage location is writable
  - Detect SSD disconnection
  - Prevent database corruption during unexpected disconnection
  - Stop database-writing tasks safely when storage unavailable
  - Recover monitoring services after reconnection
- Implement `.env` file loading and environment variable resolution
- Create configuration validation on startup

### Task 1.3: Logging System
- Implement structured JSON logging
- Human-readable development format
- File rotation (time-based or size-based)
- Tenant isolation (organization-specific log files where applicable)
- Log correlation IDs for request tracing

### Task 1.4: Database Connection & Migrations
- Initialize SQLAlchemy 2.0 async engine
- Configure SQLite with WAL mode and busy_timeout
- Set up Alembic migration framework
- Create initial migration script (all 23 tables from DATABASE_DESIGN.md)
- Test migration: `alembic upgrade head` creates database schema

### Task 1.5: Authentication Module
- FastAPI users implementation with Argon2id password hashing
- JWT access tokens + refresh token rotation
- Login/logout endpoints
- Session expiration (24h default)
- Login failure monitoring and rate limiting
- Session regeneration on login

### Task 1.6: Organization Model
- Organization CRUD endpoints
- Platform super-admin creation
- Organization-level RBAC initialization
- Multi-tenant data isolation

### Task 1.7: Tenant Isolation Middleware
- Automatic organization_id filtering on all database queries
- Cross-tenant access prevention (403 for mismatched organization)
- Middleware that infers organization from authenticated user context
- API endpoints that accept organization_id or use authenticated user's org

### Task 1.8: Initial Web Interface
- Login page (POST login, GET login form)
- Platform overview dashboard (read-only, metrics summary per organization)
- Responsive layout (mobile-first)
- Search, filtering, sorting across resource lists
- Basic navigation structure

### Task 1.9: Application Health Endpoint
- `/health` GET endpoint
- Returns: status, version, database connection, active organizations, monitoring worker count
- Used by Docker/Kubernetes liveness/readiness probes (future) and startup scripts

### Task 1.10: Foundational Testing
- Unit tests for configuration resolver
- Unit tests for logging setup
- Database migration tests (create fresh DB, upgrade head, verify tables)
- Authentication tests (login with valid/invalid credentials)
- Tenant isolation tests (cross-tenant API calls return 403)
- Integration test: app starts, DB created, health endpoint responds

## Gate Criteria for Phase 1 Exit
✅ Application starts successfully with `python main.py`
✅ SQLite database created with all tables from migrations
✅ User can register/log in via web interface
✅ No cross-tenant data access possible (tested via API)
✅ Health endpoint returns expected status
✅ All foundational functionality tested and passing

## Dependencies (to be installed in Phase 1)
- fastapi
- uvicorn[standard]
- sqlalchemy[asyncio]
- alembic
- passlib[argon2]  # Argon2id password hashing
- python-jose[cryptography]  # JWT
- pydantic[settings]  # Configuration management

## Notes
- All code should be portable; avoid Windows-specific paths hardcoded
- Use relative paths resolved by the storage-location resolver
- Documentation should be beginner-friendly (exact PowerShell commands where necessary)
- No secrets in source code or Git-tracked files