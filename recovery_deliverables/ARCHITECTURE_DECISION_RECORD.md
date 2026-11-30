# Architecture Decision Record (ADR) — COX NOC/NMS

## ADR-001: Modular Monolith with Single-Process Asyncio Workers
- **Status:** Accepted
- **Decision:** Run FastAPI (Uvicorn) and background monitoring/scheduler workers in a single Python asyncio process to fit the 8 GB RAM Windows 11 target without requiring Docker.

## ADR-002: SQLite (WAL Mode) Initially with SQLAlchemy 2.x + Alembic Migration Path to PostgreSQL
- **Status:** Accepted
- **Decision:** Store persistent database at `data/noc.db` using SQLAlchemy 2.x async (`aiosqlite`) with `WAL` mode and `busy_timeout=60000`, managed by Alembic migrations compatible with PostgreSQL.

## ADR-003: Replace `passlib` and `python-jose` for Python 3.13 Compatibility
- **Status:** Approved & Implemented (T1.1)
- **Context:** `passlib` depends on `crypt` (removed in Python 3.13); `python-jose` has maintenance/CVE concerns.
- **Decision:** Use `pwdlib[argon2]` for Argon2id password hashing, `PyJWT[crypto]` for JWT signing (`HS256`/`RS256`), and `cryptography` (Fernet) for credential encryption.

## ADR-004: Strict Separation of Cryptographic Functions
- **Status:** Approved & Implemented (T1.2)
- **Decision:** Never reuse `argon2id` as a JWT algorithm or share a single key across functions. Separate:
  1. Password hashing: `PASSWORD_HASH_ALGORITHM=argon2id` (`pwdlib[argon2]`)
  2. JWT signing: `JWT_ALGORITHM=HS256` (or `RS256`) with `JWT_SECRET_KEY`
  3. Credential encryption: `CREDENTIAL_ENCRYPTION_KEY` (Fernet)
