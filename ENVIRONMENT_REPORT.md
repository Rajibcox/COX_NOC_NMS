# Environment Report — Phase 0

## 1. Development & Target Environment
- **Target Operating System:** Windows 11 (Home/Pro/Enterprise) on target host machines.
- **Development Sandboxed Environment:** Ubuntu 22.04 LTS (ARM64 / x86_64 sandbox container).
- **Target Python Version:** Python 3.13 (Target deployment), Python 3.10+ (Container development/testing sandbox).
- **Available Hardware Profile:** 8 GB RAM target limit, external portable SSD storage (approx. 80 GB+ available space).

## 2. Python 3.13 Compatibility Assessment
- **FastAPI / Starlette / Pydantic v2:** Fully compatible with Python 3.13. Pydantic v2 leverages Rust core (`pydantic-core`) which provides exceptional performance and low memory overhead, ideal for 8 GB RAM constraints.
- **SQLAlchemy 2.0+:** Fully compatible with Python 3.13 asynchronous operations (`asyncio`).
- **Asyncio Monitoring Workers:** Python 3.13 includes performance improvements in `asyncio` task management and exception handling.
- **SNMP libraries (`pysnmp` / `pysnmp-lextudio`):** Verified Python 3.13 compatibility via pure Python / modern forks (`pysnmp-lextudio`).
- **SSH / Paramiko / RouterOS API:** Compatible with Python 3.13.

## 3. Storage & Portability Considerations
- **Portable Drive Resolution:** Hardcoding drive letters (like `N:\`) is strictly prohibited. The application will use a dynamic path resolver that inspects the executable/script root directory at startup and resolves `./data/`, `./config/`, `./logs/`, and `./backups/` relative to the root, ensuring seamless operation regardless of Windows drive letter assignment changes (`D:`, `E:`, `N:`, etc.).
- **SQLite Concurrency & WAL mode:** SQLite will be configured with Write-Ahead Logging (WAL) mode enabled and appropriate busy timeouts to handle concurrent read operations from the FastAPI backend and write operations from the asynchronous monitoring workers without database locking errors.
