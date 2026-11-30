"""
Monitoring Adapter Base — Phase 3

Standardized interface for all monitoring adapters (SNMP, ICMP, SSH, RouterOS API, etc.).
Defines the contract that every adapter must implement.
"""

from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass
class AdapterConnection:
    """Connection configuration for a device adapter."""
    device_id: str
    protocol: str  # "snmp_v1", "snmp_v2c", "snmp_v3", "icmp", "ssh", "routeros_api"
    host: str
    port: int = 161
    timeout: int = 5
    retries: int = 3
    credentials: Optional[Dict[str, Any]] = None  # Encrypted credential reference


@dataclass
class MetricResult:
    """Result of a metric collection operation."""
    device_id: str
    capability: str
    value: Optional[Any] = None
    unit: Optional[str] = None
    timestamp: Optional[datetime] = None
    source: Optional[str] = None  # "snmp", "icmp", "ssh", etc.
    success: bool = True
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


class DeviceAdapter(ABC):
    """
    Abstract base class for all device monitoring adapters.

    Every adapter must implement connect(), disconnect(), discover_capabilities(),
    and collect_metrics(). Specific metric methods (get_cpu, get_interface_status, etc.)
    are optional and should only be implemented when the underlying protocol supports them.
    """

    def __init__(self, connection: AdapterConnection):
        self.connection = connection
        self._connected = False
        self._last_error: Optional[str] = None

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def last_error(self) -> Optional[str]:
        return self._last_error

    @abstractmethod
    async def connect(self) -> bool:
        """Connect to the device. Returns True if successful."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Graceful disconnect."""
        pass

    @abstractmethod
    async def discover_capabilities(self) -> Dict[str, bool]:
        """Probe device and return dict of supported capabilities."""
        pass

    @abstractmethod
    async def collect_metrics(self) -> List[MetricResult]:
        """Collect all supported metrics from the device."""
        pass

    # --- Optional metric methods (implement when supported) ---

    async def get_ping(self) -> Optional[float]:
        """Return ping RTT in milliseconds, or None if not supported/failed."""
        return None

    async def get_uptime(self) -> Optional[str]:
        """Return device uptime string, or None."""
        return None

    async def get_version(self) -> Optional[str]:
        """Return device firmware/software version, or None."""
        return None

    async def get_cpu(self) -> Optional[float]:
        """Return CPU usage percent (0-100), or None."""
        return None

    async def get_memory(self) -> Optional[float]:
        """Return memory usage percent (0-100), or None."""
        return None

    async def get_interface_status(self) -> Dict[str, Dict]:
        """Return dict of interface_name -> {status, speed, duplex}."""
        return {}

    async def get_interface_traffic(self) -> Dict[str, Dict]:
        """Return dict of interface_name -> {rx_bytes, tx_bytes, rx_errors, tx_errors}."""
        return {}

    async def get_config(self) -> Optional[str]:
        """Return device configuration text, or None."""
        return None

    async def backup_config(self) -> Optional[str]:
        """Backup device configuration. Returns config text or None."""
        return None

    def _set_error(self, message: str) -> None:
        """Record an error message."""
        self._last_error = message

    def _clear_error(self) -> None:
        """Clear the last error."""
        self._last_error = None


# ─── End of Adapter Base ─────────────────────────────────────────────────
