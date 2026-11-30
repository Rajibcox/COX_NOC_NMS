"""
Logging System — Network NOC Platform

Structured JSON logging with:
- Human-readable console format using custom formatter (Windows path safe)
- JSON file format with rotation for structured log analysis
- Tenant isolation (organization-specific log files)
- Log correlation IDs for request tracing
- SSD-safe writing (handles disconnection gracefully)
"""

import json
import logging
import logging.handlers
import sys
import os
import time
import threading
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

# ─── Module-Level State ───────────────────────────────────────────────────

# Logger instances per organization (tenant isolation)
_organization_loggers: Dict[str, logging.Logger] = {}
_loggers_lock = threading.Lock()

# Global correlation ID for the current request/context
_correlation_id: Optional[str] = None
_correlation_id_lock = threading.Lock()

# Application-level log directory (set during config initialization)
_log_dir: Optional[Path] = None
_log_dir_lock = threading.Lock()

# ─── Correlation ID Management ────────────────────────────────────────────

def set_correlation_id(cid: Optional[str] = None) -> str:
    """Set the correlation ID for the current context."""
    global _correlation_id
    if cid is None:
        cid = str(uuid.uuid4())
    with _correlation_id_lock:
        _correlation_id = cid
    return cid

def get_correlation_id() -> Optional[str]:
    """Return the current correlation ID, or None if not set."""
    with _correlation_id_lock:
        return _correlation_id

def clear_correlation_id() -> None:
    """Clear the correlation ID (e.g., at end of request/job)."""
    global _correlation_id
    with _correlation_id_lock:
        _correlation_id = None

# ─── Project Root / Log Directory ─────────────────────────────────────────

def set_log_dir(log_dir: Path) -> None:
    """Set the application log directory (during initialization)."""
    global _log_dir
    with _log_dir_lock:
        _log_dir = log_dir.resolve()

def get_log_dir() -> Optional[Path]:
    """Return the application log directory, or None if not set."""
    with _log_dir_lock:
        return _log_dir

# ─── Custom Formatters ────────────────────────────────────────────────────

class SafeFormatter(logging.Formatter):
    """Formatter that builds message manually to avoid % formatting issues with ] in paths."""
    
    def format(self, record: logging.LogRecord) -> str:
        # Get correlation_id from record or global
        correlation_id = getattr(record, 'correlation_id', get_correlation_id() or '')
        
        # Format timestamp
        timestamp = self.formatTime(record, self.datefmt)
        
        # Build the message manually to avoid % formatting issues
        level_name = record.levelname
        logger_name = record.name
        message = record.getMessage()
        
        # Build the formatted message manually
        return f'[{timestamp}] | {level_name:<8} | {correlation_id:>36} | {logger_name:<30} | {message}'
    
    def formatTime(self, record, datefmt=None):
        ct = self.converter(record.created)
        if datefmt:
            return time.strftime(datefmt, ct)
        else:
            return time.strftime("%Y-%m-%d %H:%M:%S", ct)


class JSONFormatter(logging.Formatter):
    """JSON formatter for file logging."""
    
    def formatTime(self, record, datefmt=None):
        return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S%z")
    
    def format(self, record: logging.LogRecord) -> str:
        entry: Dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "correlation_id": getattr(record, "correlation_id", get_correlation_id() or ""),
            "module": record.name,
            "message": record.getMessage(),
            "line": record.lineno,
            "func": record.funcName,
        }
        # Add any extra attributes from the record
        for key in record.__dict__:
            if key not in (
                "name", "msg", "args", "levelname", "levelno", "pathname",
                "filename", "module", "exc_info", "exc_text", "stack_info",
                "lineno", "funcName", "message", "asctime",
            ):
                try:
                    val = record.__dict__[key]
                    if not isinstance(val, (bool, int, float, type(None))):
                        val = str(val)
                    entry[key] = val
                except Exception:
                    pass
        return json.dumps(entry, ensure_ascii=False)


class OrganizationJsonFormatter(logging.Formatter):
    """JSON formatter for organization-specific log files."""
    
    def formatTime(self, record, datefmt=None):
        return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S%z")
    
    def format(self, record: logging.LogRecord) -> str:
        entry: Dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "correlation_id": getattr(record, "correlation_id", get_correlation_id() or ""),
            "module": record.name,
            "message": record.getMessage(),
            "line": record.lineno,
            "func": record.funcName,
        }
        for key in record.__dict__:
            if key not in (
                "name", "msg", "args", "levelname", "levelno", "pathname",
                "filename", "module", "exc_info", "exc_text", "stack_info",
                "lineno", "funcName", "message", "asctime",
            ):
                try:
                    val = record.__dict__[key]
                    if not isinstance(val, (bool, int, float, type(None))):
                        val = str(val)
                    entry[key] = val
                except Exception:
                    pass
        return json.dumps(entry, ensure_ascii=False)


# ─── Correlation Filter ──────────────────────────────────────────────────

class CorrelationFilter(logging.Filter):
    """Filter that adds correlation_id to all log records."""
    
    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = getattr(record, 'correlation_id', get_correlation_id() or '')
        return True


# ─── Root Logger Setup ────────────────────────────────────────────────────

def setup_logging(log_dir: Optional[Path] = None, level: int = logging.INFO) -> None:
    """Configure the root logger with safe formatters for all handlers."""
    if log_dir is not None:
        set_log_dir(log_dir)
    
    # Get the root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Correlation filter to add correlation_id to all records
    class CorrelationFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            record.correlation_id = getattr(record, 'correlation_id', get_correlation_id() or '')
            return True
    
    # Console handler with custom formatter that avoids % formatting
    class ConsoleFormatter(logging.Formatter):
        def format(self, record: logging.LogRecord) -> str:
            timestamp = self.formatTime(record, self.datefmt)
            level_name = record.levelname
            correlation_id = getattr(record, 'correlation_id', '')
            logger_name = record.name
            message = record.getMessage()
            return f'[{timestamp}] | {level_name:<8} | {correlation_id:>36} | {logger_name:<30} | {message}'
        
        def formatTime(self, record, datefmt=None):
            ct = self.converter(record.created)
            if datefmt:
                return time.strftime(datefmt, ct)
            else:
                return time.strftime("%Y-%m-%d %H:%M:%S", ct)
    
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.INFO)
    console_handler.addFilter(CorrelationFilter())
    console_formatter = ConsoleFormatter(
        fmt='[%(asctime)s] | %(levelname)-8s | %(correlation_id)-36s | %(name)-30s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )
    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(logging.INFO)
    
    # Get the root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)
    
    # File handler with JSON formatting (if log_dir is set)
    log_dir_path = get_log_dir()
    if log_dir_path:
        log_dir_path.mkdir(parents=True, exist_ok=True)
        log_file = log_dir_path / "noc.log"
        
        file_handler = logging.handlers.TimedRotatingFileHandler(
            log_file,
            when="midnight",
            backupCount=30,
            encoding="utf-8",
        )
        file_handler.setLevel(level)
        file_handler.addFilter(CorrelationFilter())
        file_formatter = JSONFormatter()
        file_handler.setFormatter(file_formatter)
        file_handler.setLevel(level)
        logging.getLogger().addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance that inherits from root configuration."""
    return logging.getLogger(name)


# ─── Correlation ID Management ────────────────────────────────────────────

_correlation_id: Optional[str] = None
_correlation_id_lock = threading.Lock()

def set_correlation_id(cid: Optional[str] = None) -> str:
    """Set the correlation ID for the current context."""
    global _correlation_id
    if cid is None:
        cid = str(uuid.uuid4())
    with _correlation_id_lock:
        _correlation_id = cid
    return cid

def get_correlation_id() -> Optional[str]:
    """Return the current correlation ID, or None if not set."""
    with _correlation_id_lock:
        return _correlation_id

def clear_correlation_id() -> None:
    """Clear the correlation ID (e.g., at end of request/job)."""
    global _correlation_id
    with _correlation_id_lock:
        _correlation_id = None

# ─── Project Root / Log Directory ─────────────────────────────────────────

def set_log_dir(log_dir: Path) -> None:
    """Set the application log directory (during initialization)."""
    global _log_dir
    with _log_dir_lock:
        _log_dir = log_dir.resolve()

def get_log_dir() -> Optional[Path]:
    """Return the application log directory, or None if not set."""
    with _log_dir_lock:
        return _log_dir

# ─── Organization-Specific Logger Setup ──────────────────────────────────

_organization_loggers: Dict[str, logging.Logger] = {}
_loggers_lock = threading.Lock()

def get_organization_logger(org_id: str) -> logging.Logger:
    """Get or create a logger instance for a specific organization.
    
    Tenant isolation: each organization gets its own log file.
    Log file naming: {org_id}_app.log
    """
    with _loggers_lock:
        if org_id in _organization_loggers:
            return _organization_loggers[org_id]
    
    # Create logger
    logger_name = f"noc.{org_id}"
    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.INFO)
    
    # Avoid adding handlers if already configured
    if logger.handlers:
        _organization_loggers[org_id] = logger
        return logger
    
    # Create log directory if needed
    log_dir = get_log_dir()
    if log_dir is None:
        log_dir = Path("./logs")
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    
    # Log file path: {org_id}_app.log
    log_file = log_dir / f"{org_id}_app.log"
    
    # Console handler (STDERR) — human-readable
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.INFO)
    
    class OrgConsoleFormatter(logging.Formatter):
        def format(self, record):
            timestamp = self.formatTime(record, self.datefmt)
            level_name = record.levelname
            correlation_id = getattr(record, 'correlation_id', '')
            logger_name = record.name
            message = record.getMessage()
            return f'[{timestamp}] | {level_name:<8} | {correlation_id:>36} | {logger_name:<30} | {message}'
        
        def formatTime(self, record, datefmt=None):
            ct = self.converter(record.created)
            if datefmt:
                return time.strftime(datefmt, ct)
            else:
                return time.strftime("%Y-%m-%d %H:%M:%S", ct)
    
    console_format = OrgConsoleFormatter(
        fmt='[%(asctime)s] | %(levelname)-8s | %(correlation_id)-36s | %(name)-30s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )
    console_handler.setFormatter(console_format)
    
    # File handler — JSON format for structured logging
    file_handler = logging.handlers.TimedRotatingFileHandler(
        log_file,
        when="midnight",
        backupCount=30,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    
    file_formatter = OrganizationJsonFormatter()
    file_handler.setFormatter(file_formatter)
    
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    with _loggers_lock:
        _organization_loggers[org_id] = logger
    
    return logger


# ─── Convenience Functions ────────────────────────────────────────────────

def info(msg: str, org_id: str = "", correlation_id: Optional[str] = None, extra: Optional[Dict[str, Any]] = None) -> None:
    """Log an info message with optional organization, correlation ID, and extra data."""
    if correlation_id is not None:
        set_correlation_id(correlation_id)
    
    extra_dict: Dict[str, Any] = {}
    if extra:
        extra_dict.update(extra)
    if correlation_id is not None:
        extra_dict["correlation_id"] = correlation_id
    if org_id:
        extra_dict["org_id"] = org_id
    
    logger = get_organization_logger(org_id) if org_id else get_logger("")
    logger.info(msg, extra=extra_dict)

def warning(msg: str, org_id: str = "", correlation_id: Optional[str] = None, extra: Optional[Dict[str, Any]] = None) -> None:
    if correlation_id is not None:
        set_correlation_id(correlation_id)
    extra_dict: Dict[str, Any] = {}
    if extra:
        extra_dict.update(extra)
    if correlation_id is not None:
        extra_dict["correlation_id"] = correlation_id
    if org_id:
        extra_dict["org_id"] = org_id
    logger = get_organization_logger(org_id) if org_id else get_logger("")
    logger.warning(msg, extra=extra_dict)

def error(msg: str, org_id: str = "", correlation_id: Optional[str] = None, extra: Optional[Dict[str, Any]] = None) -> None:
    if correlation_id is not None:
        set_correlation_id(correlation_id)
    extra_dict: Dict[str, Any] = {}
    if extra:
        extra_dict.update(extra)
    if correlation_id is not None:
        extra_dict["correlation_id"] = correlation_id
    if org_id:
        extra_dict["org_id"] = org_id
    logger = get_organization_logger(org_id) if org_id else get_logger("")
    logger.error(msg, extra=extra_dict)

def critical(msg: str, org_id: str = "", correlation_id: Optional[str] = None, extra: Optional[Dict[str, Any]] = None) -> None:
    if correlation_id is not None:
        set_correlation_id(correlation_id)
    extra_dict: Dict[str, Any] = {}
    if extra:
        extra_dict.update(extra)
    if correlation_id is not None:
        extra_dict["correlation_id"] = correlation_id
    if org_id:
        extra_dict["org_id"] = org_id
    logger = get_organization_logger(org_id) if org_id else get_logger("")
    logger.critical(msg, extra=extra_dict)

# ─── SSD-Safe Path Validation ─────────────────────────────────────────────

def is_path_writable(path: Path) -> bool:
    """Check if a path is writable; returns False gracefully if not."""
    try:
        test_file = path / ".write_guard"
        test_file.write_text("")
        test_file.unlink(missing_ok=True)
        return True
    except Exception:
        return False

# ─── Module-Level Initialization ──────────────────────────────────────────

# Print resolution info to stderr for debugging (visible in logs)
try:
    from core.config import get_project_root
    root = get_project_root()
    print(f"[config] Project root resolved to: {root}", file=sys.stderr)
except Exception:
    print("[config] Warning: Could not auto-resolve project root. Set PROJECT_ROOT env var or ensure running from project directory.", file=sys.stderr)

# ─── End of Logging Module ────────────────────────────────────────────────
