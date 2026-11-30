"""
Configuration System — Network NOC Platform

Portable storage-location resolver and environment configuration loader.
Handles drive-letter independence, .env parsing, and startup validation.

CRITICAL: Never hardcode drive letters. All paths are resolved relative to
the project installation directory, detected at startup.

This module does NOT depend on python-dotenv. It parses .env files manually
to avoid dependency issues in restricted environments.
"""

import os
import sys
import pathlib
from typing import Optional, Dict, Any, List

class ProjectRootNotFound(FileNotFoundError):
    """The configured project root is missing (e.g. external drive disconnected)."""


# ─── Project Root Detection ───────────────────────────────────────────────

def resolve_project_root() -> pathlib.Path:
    """
    Detect the project installation directory.
    
    Strategy (in order of preference):
    1. Environment variable PROJECT_ROOT (if set and valid)
    2. The directory containing the currently running script/module
    3. The current working directory (as fallback)
    
    Returns:
        pathlib.Path: Absolute path to the project root.
    """
    # Check explicit override first. An explicit PROJECT_ROOT that does not exist
    # (e.g. external SSD disconnected) must NOT silently fall back to another
    # folder, or a fresh empty tree could be created in the wrong place.
    env_root = os.environ.get("PROJECT_ROOT")
    if env_root:
        p = pathlib.Path(env_root).resolve()
        if p.is_dir():
            return p
        raise ProjectRootNotFound(
            f"PROJECT_ROOT is set but the directory does not exist: {env_root}. "
            "Is the external drive connected?"
        )

    # Strategy 2: the folder that contains this package (core/config.py -> project root).
    # Independent of the working directory and of the drive letter.
    try:
        pkg_root = pathlib.Path(__file__).resolve().parent.parent
        if (pkg_root / "core" / "config.py").is_file():
            return pkg_root
    except Exception:
        pass

    # Strategy 3: Current working directory
    cwd = pathlib.Path.cwd().resolve()
    if any((cwd / d).is_dir() for d in {"app", "core", "database", "data"}):
        return cwd

    return pathlib.Path.cwd().resolve()


# ─── Portable Path Resolution ─────────────────────────────────────────────

_PROJECT_ROOT: Optional[pathlib.Path] = None
_ResolutionAttempted: bool = False


def set_project_root(root: pathlib.Path) -> None:
    global _PROJECT_ROOT
    _PROJECT_ROOT = root.resolve()
    _resolved_paths.clear()  # cached paths belong to the previous root

def get_project_root() -> pathlib.Path:
    global _PROJECT_ROOT, _ResolutionAttempted
    if _PROJECT_ROOT is not None and _PROJECT_ROOT.is_dir():
        return _PROJECT_ROOT

    if not _ResolutionAttempted:
        _ResolutionAttempted = True
        resolved = resolve_project_root()
        set_project_root(resolved)

    return _PROJECT_ROOT


# ─── Base Directory Constants (relative to project root) ──────────────────

BASE_DIR_NAMES = {
    "app": "app",
    "core": "core",
    "api": "api",
    "database": "database",
    "models": "models",
    "schemas": "schemas",
    "services": "services",
    "adapters": "adapters",
    "discovery": "discovery",
    "monitoring": "monitoring",
    "incidents": "incidents",
    "analytics": "analytics",
    "notifications": "notifications",
    "integrations": "integrations",
    "security": "security",
    "scheduler": "scheduler",
    "web": "web",
    "config": "config",
    "data": "data",
    "database_local": "database",
    "credentials": "credentials",
    "uploads": "uploads",
    "imports": "imports",
    "exports": "exports",
    "logs": "logs",
    "backups": "backups",
    "reports": "reports",
    "plugins": "plugins",
    "documentation": "documentation",
    "tests": "tests",
    "scripts": "scripts",
    "deployment": "deployment",
}

_resolved_paths: Dict[str, pathlib.Path] = {}

def _resolve_path(name: str) -> pathlib.Path:
    if name in _resolved_paths:
        return _resolved_paths[name]
    root = get_project_root()
    base_dir = BASE_DIR_NAMES.get(name)
    if base_dir is None:
        raise KeyError(f"Unknown base path name: {name}")
    p = root / base_dir
    _resolved_paths[name] = p
    return p


# ─── Public Convenience Functions ─────────────────────────────────────────

def get_data_dir() -> pathlib.Path:
    return _resolve_path("data")

def get_logs_dir() -> pathlib.Path:
    return _resolve_path("logs")

def get_backups_dir() -> pathlib.Path:
    return _resolve_path("backups")

def get_db_path() -> pathlib.Path:
    """Database file. NOC_DB_PATH overrides; default is <project root>/data/noc.db
    (matches .env.example, .gitignore and the deployment docs)."""
    override = os.environ.get("NOC_DB_PATH")
    if override:
        return pathlib.Path(override)
    return _resolve_path("data") / "noc.db"

def get_config_dir() -> pathlib.Path:
    return _resolve_path("config")

def get_app_dir() -> pathlib.Path:
    return _resolve_path("app")

def get_env_path() -> Optional[pathlib.Path]:
    for p in (get_config_dir() / ".env", get_project_root() / ".env"):
        if p.is_file():
            return p
    return None

# ─── Manual .env Parsing (no python-dotenv dependency) ───────────────────

def parse_env_file(path: pathlib.Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip()
                if len(value) >= 2 and ((value.startswith('"') and value.endswith('"')) or
                                        (value.startswith("'") and value.endswith("'"))):
                    value = value[1:-1]
                else:
                    # unquoted value: drop an inline "  # comment"
                    for marker in (" #", "\t#"):
                        idx = value.find(marker)
                        if idx != -1:
                            value = value[:idx].rstrip()
                            break
                data[key] = value
    except Exception as e:
        import sys as _sys
        print(f"[config] Warning: Could not parse .env file {path}: {e}", file=_sys.stderr)
    return data

def load_env(override: bool = False) -> Dict[str, str]:
    env_path = get_env_path()
    if env_path is None:
        return {}
    data = parse_env_file(env_path)
    if override:
        for key, value in data.items():
            os.environ[key] = value
    else:
        for key, value in data.items():
            if key not in os.environ:
                os.environ[key] = value
    return data

# ─── Startup Validation ───────────────────────────────────────────────────

def validate_startup() -> List[str]:
    warnings: List[str] = []
    root = get_project_root()

    data_dir = get_data_dir()
    if not data_dir.is_dir():
        warnings.append(f"DATA directory not found: {data_dir}")
    else:
        test_file = data_dir / ".write_test"
        try:
            test_file.write_text("")
            test_file.unlink(missing_ok=True)
        except Exception as e:
            warnings.append(f"DATA directory not writable: {data_dir} ({e})")

    logs_dir = get_logs_dir()
    if not logs_dir.is_dir():
        warnings.append(f"LOGS directory not found: {logs_dir}")
    else:
        test_file = logs_dir / ".write_test"
        try:
            test_file.write_text("")
            test_file.unlink(missing_ok=True)
        except Exception as e:
            warnings.append(f"LOGS directory not writable: {logs_dir} ({e})")

    backups_dir = get_backups_dir()
    if not backups_dir.is_dir():
        try:
            backups_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            warnings.append(f"Could not create BACKUPS directory: {backups_dir} ({e})")

    env_path = get_env_path()
    if env_path is None:
        warnings.append(".env file not found in config directory — using system environment variables")
    else:
        env_vars = parse_env_file(env_path)
        secret_key = env_vars.get("SECRET_KEY", "")
        placeholder = "CHANGE_THIS_TO_A_SECURE_ARGON2ID_COMPATIBLE_KEY"
        if not secret_key or secret_key == placeholder:
            warnings.append("SECRET_KEY not configured in .env — generate a secure key (see .env.example)")

    db_path = get_db_path()
    if db_path.is_file():
        try:
            import sqlite3
            conn = sqlite3.connect(str(db_path))
            conn.execute("PRAGMA journal_mode")
            conn.close()
        except Exception as e:
            warnings.append(f"Database file exists but is not readable: {db_path} ({e})")

    return warnings

# ─── SSD Disconnection / Reconnection Detection ───────────────────────────

def is_storage_accessible() -> bool:
    data_dir = get_data_dir()
    if not data_dir.is_dir():
        return False
    test_file = data_dir / ".access_test"
    try:
        test_file.write_text("")
        test_file.unlink(missing_ok=True)
        return True
    except Exception:
        return False

# ─── Module-Level Initialization ──────────────────────────────────────────

_PROJECT_ROOT: Optional[pathlib.Path] = None
_ResolutionAttempted: bool = False

try:
    root = resolve_project_root()
    set_project_root(root)
except Exception:
    pass

import sys as _sys
try:
    root = get_project_root()
    print(f"[config] Project root resolved to: {root}", file=_sys.stderr)
except Exception:
    print("[config] Warning: Could not auto-resolve project root. Set PROJECT_ROOT env var or ensure running from project directory.", file=_sys.stderr)
