# T1.2 Portable Configuration Recovery Report — COX NOC/NMS

**Completed:** 2026-11-29  
**Modified Files:** `core/config.py`, `.env.example`  
**New Test File:** `tests/test_config.py`

---

## 1. Defects Resolved

1. **Root Detection Fixed:** `resolve_project_root()` previously checked `Path(__file__).resolve().parent` (`core/`), which failed unless `cwd` was the root. Now resolves `Path(__file__).resolve().parent.parent` (or `PROJECT_ROOT` env var).
2. **Authoritative `.env` Location Fixed:** `get_env_path()` now loads `<project_root>/.env` (with optional `NOC_ENV_FILE` override) instead of `config/.env`.
3. **Database Path Unified:** `get_db_path()` now points to `<data_dir>/noc.db` (`data/noc.db`), matching `.env.example` and `.bat` scripts (previously conflicted with `database/noc.db`).
4. **Drive-Letter Independence:** Zero hardcoded drive letters. All runtime directories (`data/`, `logs/`, `backups/`, `credentials/`, `uploads/`, `imports/`, `exports/`, `reports/`) resolve dynamically relative to `project_root` (or explicit `NOC_*_DIR` overrides).
5. **Cryptographic Function Separation Enforced:**
   - `PASSWORD_HASH_ALGORITHM=argon2id` (password hashing only via `pwdlib`)
   - `JWT_ALGORITHM=HS256` (or `RS256` — `argon2id` explicitly rejected with `ConfigurationError`) + `JWT_SECRET_KEY`
   - `CREDENTIAL_ENCRYPTION_KEY` (dedicated Fernet key)
6. **Secret Protection:** `AppConfig` marks keys `repr=False`, `to_safe_dict()` exposes only boolean `*_configured` flags, and `validate_startup()` rejects placeholders and unevaluated `$(...)` shell expressions without printing secret values.

---

## 2. Automated Test Results (`tests/test_config.py`)

Executed on **Python 3.12.13** and **Python 3.14** (`8/8` tests passing on both):
- `test_root_resolution_finds_project_root` — **PASS**
- `test_root_env_loading_and_crypto_separation` — **PASS**
- `test_missing_env_file_handled_gracefully` — **PASS**
- `test_invalid_jwt_algorithm_argon2id_rejected` — **PASS**
- `test_invalid_port_rejected` — **PASS**
- `test_environment_variable_overrides_env_file` — **PASS**
- `test_drive_letter_change_simulation` (simulated `N:` -> `E:` SSD move) — **PASS**
- `test_no_secrets_in_repr_safe_dict_or_warnings` — **PASS**
