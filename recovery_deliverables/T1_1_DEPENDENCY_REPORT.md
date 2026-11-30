# T1.1 Dependency Compatibility Report — COX NOC/NMS

**Completed:** 2026-11-29  
**Target Environment:** Windows 11, Python 3.13  
**Local Test Host:** macOS (Python 3.12.13 and Python 3.14; Python 3.9.6 system)

---

## 1. Changes Made to `requirements.txt`

| Package | Action | Reason |
|---|---|---|
| `passlib[argon2]>=1.7.4` | **Removed** | Unmaintained; depends on `crypt` stdlib module removed in Python 3.13. |
| `pwdlib[argon2]>=0.2.1,<1.0.0` | **Added** | Modern Argon2id password hashing using `argon2-cffi`, Python 3.13 compatible. |
| `python-jose[cryptography]>=3.3.0` | **Removed** | Maintenance/CVE concerns and `datetime.utcnow` deprecations. |
| `PyJWT[crypto]>=2.9.0,<3.0.0` | **Added** | Active, standard JWT signing/verification (`HS256`/`RS256`). |
| `asyncio-mqtt>=0.16.0` | **Removed** | Deprecated/superseded by `aiomqtt` and unused in codebase. |
| `pydantic[settings]>=2.5.0` | **Replaced** | Split into `pydantic>=2.9.0,<3.0.0` and `pydantic-settings>=2.6.0,<3.0.0`. |
| `aiosqlite>=0.20.0,<1.0.0` | **Added** | Required by `sqlalchemy[asyncio]` for async SQLite (`T1.3`). |
| `cryptography>=43.0.0,<45.0.0` | **Added** | Required for Fernet credential encryption at rest (`Phase 2`). |
| `jinja2`, `python-multipart`, `httpx` | **Added** | Required for FastAPI template rendering, form login, and `TestClient`. |
| All retained packages | **Pinned** | Added upper/lower bounds (`>=...,<...`) for reproducible installs. |

---

## 2. Verification & Honest Limitations

- **Verified:** `tests/test_dependencies.py` (`3/3` tests passing on Python 3.12.13 and Python 3.14) confirms `passlib`, `python-jose`, and `asyncio-mqtt` are removed, required replacements are present, and every dependency has version bounds.
- **Blocked in Sandbox (Not Claimed Verified):**
  1. Clean `pip install -r requirements.txt` inside the macOS sandbox failed with `SSLCertVerificationError('OSStatus -26276')` because the Seatbelt sandbox blocks macOS Keychain/Security framework access during `pip` TLS verification.
  2. Python 3.13 is not installed on this macOS host (`3.12.13` and `3.14` are present).
- **Required Owner Verification on Windows 11 (Python 3.13):**
  ```powershell
  python --version
  python -m venv .venv_verify
  .\.venv_verify\Scripts\Activate.ps1
  pip install -r requirements.txt
  python -c "import fastapi, uvicorn, sqlalchemy, aiosqlite, alembic, pwdlib, jwt, cryptography, pydantic, pydantic_settings; print('ALL IMPORTS OK')"
  ```
