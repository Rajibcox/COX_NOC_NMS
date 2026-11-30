# Architecture Decision Record (ADR) — COX NOC/NMS

---

## ADR-001: Modular Monolith with Single-Process Asyncio Workers
- **Status:** Proposed (Aligned with Part 7)
- **Context:** Target environment is Windows 11 with ~8 GB RAM on a portable external SSD.
- **Decision:** Run FastAPI (Uvicorn) and `PollingWorker`/scheduler tasks inside a single Python asyncio process (modular monolith) rather than separate Docker containers, Redis/Celery brokers, or microservices.
- **Consequences:** Low memory footprint (<300 MB), zero Docker requirement, simple Windows startup/shutdown, and clean in-process lifecycle management.

## ADR-002: SQLite (WAL Mode) Initially with SQLAlchemy 2.x + Alembic Migration Path to PostgreSQL
- **Status:** Proposed (Aligned with Part 4 & Part 7)
- **Context:** Up to ~100 devices initially on a portable SSD, with future VPS/server scaling.
- **Decision:** Use SQLAlchemy 2.x async ORM with `aiosqlite` (`PRAGMA journal_mode=WAL`, `PRAGMA synchronous=NORMAL`, `PRAGMA busy_timeout=60000`) and a coordinated DB-writer queue/lock to prevent `database is locked` errors, backed by Alembic migrations that target both SQLite and PostgreSQL.
- **Consequences:** Portable single-file database (`data/noc.db`), zero external DB install on Windows, smooth migration to PostgreSQL when scaling.

## ADR-003: Replace `passlib` and `python-jose` for Python 3.13 Compatibility
- **Status:** Proposed (Requires Owner Approval)
- **Context:** `requirements.txt` specifies `passlib[argon2]>=1.7.4` and `python-jose[cryptography]>=3.3.0`. `passlib` imports the `crypt` stdlib module removed in Python 3.13; `python-jose` has unpatched maintenance/CVE concerns.
- **Decision:** Replace `passlib[argon2]` with `pwdlib[argon2]` (or `argon2-cffi`) and `python-jose` with `PyJWT[crypto]>=2.8.0`.
- **Consequences:** Full Python 3.13 compatibility, active security maintenance, and standard Argon2id + JWT support.

## ADR-004: Replace Blocking Raw-Socket SNMP/ICMP with Non-Blocking Asyncio I/O
- **Status:** Proposed
- **Context:** Current `SNMPAdapter` and `ICMPAdapter` use blocking `socket.recvfrom`, `subprocess.run`, and `time.sleep(0.5)` inside `async def` methods, freezing the event loop.
- **Decision:** Use non-blocking asyncio UDP/subprocess (`asyncio.create_subprocess_exec`, `asyncio.sleep`, and `pysnmp` / async UDP transport) for all polling adapters.
- **Consequences:** Concurrent polling of 100+ devices without blocking the web dashboard.

## ADR-005: Separate Code-Level Mock Tests from Hardware Validation
- **Status:** Accepted (Aligned with Part 10)
- **Context:** No physical MikroTik, OLT, or Switch hardware is currently connected to the dev environment.
- **Decision:** Never mark hardware compatibility as `TESTED` without real device/MIB evidence; use mock/recorded responses for unit tests and label hardware status `BLOCKED BY HARDWARE VALIDATION` until verified on real equipment.
