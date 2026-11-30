"""
OLT Profile Framework — Phase 5

Defines the framework for OLT (Optical Line Terminal) monitoring profiles.
Supports vendor-specific PON/GPON metrics with validated MIB OIDs.

CRITICAL: Read-only monitoring. Unknown OIDs return UNKNOWN — never fabricated.
"""

from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult


@dataclass
class OLTProfile:
    """
    OLT capability profile defining supported metrics and required MIB OIDs.
    
    Each vendor/model/firmware combination has a profile specifying:
    - Which OLT capabilities are supported
    - The exact OIDs for each metric
    - Validation status (TESTED, UNSUPPORTED, NOT_TESTED)
    - Known limitations
    """
    name: str  # e.g., "huawei_ma5600_vrp8", "vsol_olt_gpon"
    vendor: str  # e.g., "Huawei", "VSOL", "BDCOM", "DBC", "C-DATA", "ECOM", "Generic"
    model_pattern: str  # Regex pattern for model matching
    firmware_min: Optional[str] = None  # Minimum firmware version
    firmware_max: Optional[str] = None  # Maximum firmware version
    
    # Supported capabilities with their OIDs
    capabilities: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    # Profile metadata
    testing_status: str = "NOT_TESTED"  # TESTED, PARTIAL, UNSUPPORTED, NOT_TESTED
    limitations: List[str] = field(default_factory=list)
    validated_date: Optional[str] = None
    validated_by: Optional[str] = None

    def supports(self, capability: str) -> bool:
        """Check if this profile supports a capability."""
        return capability in self.capabilities

    def get_oid(self, capability: str, index: Optional[str] = None) -> Optional[str]:
        """Get the OID for a capability, optionally with an index."""
        if capability not in self.capabilities:
            return None
        oid = self.capabilities[capability].get("oid")
        if index and oid:
            return f"{oid}.{index}"
        return oid

    def get_all_oids(self) -> Dict[str, str]:
        """Get all OIDs in this profile."""
        return {cap: info.get("oid") for cap, info in self.capabilities.items() if info.get("oid")}


# ─── Standard OLT Capabilities and Generic OIDs ────────────────────────────

# These are the standard capabilities an OLT profile can support
# Each capability maps to a metric name and expected unit

OLT_CAPABILITIES = {
    "olt_reachability": {
        "description": "OLT device reachability via ICMP/SNMP",
        "unit": "boolean",
    },
    "olt_cpu": {
        "description": "OLT CPU utilization",
        "unit": "percent",
    },
    "olt_memory": {
        "description": "OLT memory utilization",
        "unit": "percent",
    },
    "olt_temperature": {
        "description": "OLT chassis temperature",
        "unit": "celsius",
    },
    "olt_power_supply": {
        "description": "OLT power supply status",
        "unit": "status",
    },
    "olt_fan_status": {
        "description": "OLT fan status",
        "unit": "status",
    },
    "pon_port_status": {
        "description": "PON port operational status",
        "unit": "status",
    },
    "pon_utilization": {
        "description": "PON port bandwidth utilization",
        "unit": "percent",
    },
    "pon_bandwidth": {
        "description": "PON port allocated bandwidth",
        "unit": "mbps",
    },
    "onu_registration": {
        "description": "ONU/ONT registration status",
        "unit": "count",
    },
    "onu_online_status": {
        "description": "ONU/ONT online/offline status",
        "unit": "status",
    },
    "onu_optical_rx": {
        "description": "ONU/ONT optical RX power",
        "unit": "dbm",
    },
    "onu_optical_tx": {
        "description": "ONU/ONT optical TX power",
        "unit": "dbm",
    },
    "optical_thresholds": {
        "description": "Optical power threshold events",
        "unit": "event",
    },
    "los_events": {
        "description": "Loss of Signal events",
        "unit": "event",
    },
    "pon_failures": {
        "description": "PON port failures",
        "unit": "count",
    },
    "ont_disconnection": {
        "description": "ONT disconnection events",
        "unit": "event",
    },
    "ont_registration_changes": {
        "description": "ONT registration changes",
        "unit": "event",
    },
    "pon_port_errors": {
        "description": "PON port error counters",
        "unit": "count",
    },
}


# ─── Generic OLT Profile (Fallback) ────────────────────────────────────────

GENERIC_OLT_PROFILE = OLTProfile(
    name="generic_olt",
    vendor="Generic",
    model_pattern=".*",
    testing_status="PARTIAL",
    capabilities={
        "olt_reachability": {"oid": "1.3.6.1.2.1.1.1.0", "method": "snmp_get"},  # sysDescr
        "olt_cpu": {"oid": "1.3.6.1.2.1.25.3.3.1.2.1", "method": "snmp_get"},  # hrProcessorLoad
        "olt_memory": {"oid": "1.3.6.1.2.1.25.2.2.0", "method": "snmp_get"},  # hrMemorySize
    },
    limitations=[
        "Only basic reachability and system metrics",
        "No PON/ONU metrics without vendor-specific MIBs",
        "Optical monitoring requires vendor MIBs",
    ],
)


# ─── Profile Registry ──────────────────────────────────────────────────────

class OLTProfileRegistry:
    """Registry for OLT profiles with lookup by vendor/model/firmware."""

    def __init__(self):
        self._profiles: Dict[str, OLTProfile] = {}
        self._register_default_profiles()

    def _register_default_profiles(self):
        """Register the default/generic profile."""
        self.register(GENERIC_OLT_PROFILE)

    def register(self, profile: OLTProfile) -> None:
        """Register a profile."""
        key = f"{profile.vendor.lower()}_{profile.name}"
        self._profiles[key] = profile

    def get(self, vendor: str, name: str) -> Optional[OLTProfile]:
        """Get a specific profile by vendor and name."""
        key = f"{vendor.lower()}_{name}"
        return self._profiles.get(key)

    def find_matching(self, vendor: str, model: str, firmware: Optional[str] = None) -> Optional[OLTProfile]:
        """
        Find the best matching profile for a device.
        
        Priority: exact vendor/model match > vendor-only match > generic.
        """
        vendor_lower = vendor.lower()
        
        # Try exact vendor + model match
        for key, profile in self._profiles.items():
            if vendor_lower in key.lower():
                import re
                if re.search(profile.model_pattern, model, re.IGNORECASE):
                    # Check firmware range if specified
                    if firmware and profile.firmware_min:
                        if self._version_compare(firmware, profile.firmware_min) < 0:
                            continue
                    if firmware and profile.firmware_max:
                        if self._version_compare(firmware, profile.firmware_max) > 0:
                            continue
                    return profile
        
        # Fallback to generic
        return self._profiles.get("generic_generic_olt")

    def list_all(self) -> List[OLTProfile]:
        """List all registered profiles."""
        return list(self._profiles.values())

    def _version_compare(self, v1: str, v2: str) -> int:
        """Compare two version strings. Returns -1, 0, or 1."""
        try:
            parts1 = [int(p) for p in v1.split(".")]
            parts2 = [int(p) for p in v2.split(".")]
            for p1, p2 in zip(parts1, parts2):
                if p1 < p2:
                    return -1
                elif p1 > p2:
                    return 1
            if len(parts1) < len(parts2):
                return -1
            elif len(parts1) > len(parts2):
                return 1
            return 0
        except Exception:
            return 0


# ─── Global Registry Instance ──────────────────────────────────────────────

_olt_profile_registry: Optional[OLTProfileRegistry] = None


def get_olt_profile_registry() -> OLTProfileRegistry:
    """Get the global OLT profile registry."""
    global _olt_profile_registry
    if _olt_profile_registry is None:
        _olt_profile_registry = OLTProfileRegistry()
    return _olt_profile_registry


# ─── End of OLT Profile Framework ──────────────────────────────────────────
