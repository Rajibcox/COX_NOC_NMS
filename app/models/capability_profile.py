"""
Capability Profile Model — Phase 2

Defines what monitoring capabilities an asset supports and which adapter to use.

CRITICAL: SQLAlchemy 2.0 dependency. Pure-Python fallback provided.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID, uuid4


class CapabilityProfile:
    """
    Defines a capability profile for a class of devices.

    Attributes:
        id: UUID — primary key
        name: str — profile name (e.g., "mikrotik-routeros-7x")
        vendor: str — vendor name
        model_pattern: Optional[str] — regex pattern for model matching
        firmware_min: Optional[str] — minimum firmware version
        firmware_max: Optional[str] — maximum firmware version
        supported_capabilities: List[str] — capabilities this profile supports
        monitoring_interval: int — default polling interval in seconds
        snmp_udp_port: Optional[int] — custom SNMP port (default 161)
        created_at: datetime
        updated_at: datetime
    """

    SUPPORTED_CAPABILITIES = [
        "ping", "snmp", "cpu_monitoring", "memory_monitoring",
        "interface_monitoring", "interface_traffic", "interface_errors",
        "routing_monitoring", "pppoe_monitoring", "dhcp_monitoring",
        "optical_monitoring", "pon_monitoring", "ont_registration",
        "temperature", "power_status", "syslog", "config_backup",
        "remote_command_execution",
    ]

    def __init__(
        self,
        name: str,
        vendor: str,
        model_pattern: Optional[str] = None,
        firmware_min: Optional[str] = None,
        firmware_max: Optional[str] = None,
        supported_capabilities: Optional[List[str]] = None,
        monitoring_interval: int = 60,
        snmp_udp_port: Optional[int] = 161,
    ):
        # Validate capabilities
        if supported_capabilities:
            for cap in supported_capabilities:
                if cap not in self.SUPPORTED_CAPABILITIES:
                    raise ValueError(f"Unsupported capability: {cap}")

        self.id = uuid4()
        self.name = name
        self.vendor = vendor
        self.model_pattern = model_pattern
        self.firmware_min = firmware_min
        self.firmware_max = firmware_max
        self.supported_capabilities = supported_capabilities or ["ping"]
        self.monitoring_interval = monitoring_interval
        self.snmp_udp_port = snmp_udp_port
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def supports_capability(self, capability: str) -> bool:
        """Check if this profile supports a given capability."""
        return capability in self.supported_capabilities

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "name": self.name,
            "vendor": self.vendor,
            "model_pattern": self.model_pattern,
            "firmware_min": self.firmware_min,
            "firmware_max": self.firmware_max,
            "supported_capabilities": self.supported_capabilities,
            "monitoring_interval": self.monitoring_interval,
            "snmp_udp_port": self.snmp_udp_port,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<CapabilityProfile id={self.id} name={self.name} vendor={self.vendor}>"


# ─── Capability Profile CRUD (Pure-Python Fallback) ──────────────────────

class CapabilityProfileCRUD:
    """Pure-Python CapabilityProfile CRUD operations."""

    def __init__(self):
        self._profiles: dict = {}  # id -> CapabilityProfile
        self._name_index: dict = {}  # name -> profile_id

    def create(
        self,
        name: str,
        vendor: str,
        model_pattern: Optional[str] = None,
        firmware_min: Optional[str] = None,
        firmware_max: Optional[str] = None,
        supported_capabilities: Optional[List[str]] = None,
        monitoring_interval: int = 60,
        snmp_udp_port: Optional[int] = 161,
    ) -> CapabilityProfile:
        """Create a new capability profile."""
        profile = CapabilityProfile(
            name=name, vendor=vendor, model_pattern=model_pattern,
            firmware_min=firmware_min, firmware_max=firmware_max,
            supported_capabilities=supported_capabilities,
            monitoring_interval=monitoring_interval,
            snmp_udp_port=snmp_udp_port,
        )
        self._profiles[profile.id] = profile
        self._name_index[name] = profile.id
        return profile

    def get_by_id(self, profile_id: UUID) -> Optional[CapabilityProfile]:
        return self._profiles.get(profile_id)

    def get_by_name(self, name: str) -> Optional[CapabilityProfile]:
        pid = self._name_index.get(name)
        if pid:
            return self._profiles.get(pid)
        return None

    def list_all(self) -> List[CapabilityProfile]:
        return list(self._profiles.values())

    def update(self, profile_id: UUID, **updates) -> Optional[CapabilityProfile]:
        profile = self._profiles.get(profile_id)
        if profile is None:
            return None

        allowed_fields = {
            "name", "vendor", "model_pattern", "firmware_min", "firmware_max",
            "supported_capabilities", "monitoring_interval", "snmp_udp_port",
        }
        for key, value in updates.items():
            if key in allowed_fields:
                if key == "name":
                    # Update name index
                    old_name = profile.name
                    if old_name in self._name_index:
                        del self._name_index[old_name]
                    self._name_index[value] = profile_id
                setattr(profile, key, value)

        profile.updated_at = datetime.utcnow()
        return profile

    def delete(self, profile_id: UUID) -> bool:
        profile = self._profiles.pop(profile_id, None)
        if profile is None:
            return False
        self._name_index.pop(profile.name, None)
        return True


# ─── End of Capability Profile Model ─────────────────────────────────────
