"""
Switch Profile Framework — Phase 5

Defines the framework for switch monitoring profiles.
Supports vendor-specific switch metrics with validated MIB OIDs.

CRITICAL: Read-only monitoring. Unknown OIDs return UNKNOWN — never fabricated.
"""

from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult


@dataclass
class SwitchProfile:
    """
    Switch capability profile defining supported metrics and required MIB OIDs.
    """
    name: str  # e.g., "cisco_catalyst_iosxe", "huawei_s5700_vrp"
    vendor: str  # e.g., "Cisco", "Huawei", "D-Link", "Ruijie", "TP-Link", "MikroTik", "Generic"
    model_pattern: str  # Regex pattern for model matching
    firmware_min: Optional[str] = None
    firmware_max: Optional[str] = None
    
    # Supported capabilities with their OIDs
    capabilities: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    # Profile metadata
    testing_status: str = "NOT_TESTED"  # TESTED, PARTIAL, UNSUPPORTED, NOT_TESTED
    limitations: List[str] = field(default_factory=list)
    validated_date: Optional[str] = None
    validated_by: Optional[str] = None

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities

    def get_oid(self, capability: str, index: Optional[str] = None) -> Optional[str]:
        if capability not in self.capabilities:
            return None
        oid = self.capabilities[capability].get("oid")
        if index and oid:
            return f"{oid}.{index}"
        return oid


# ─── Standard Switch Capabilities ────────────────────────────────────────

SWITCH_CAPABILITIES = {
    "device_availability": {"description": "Switch reachability", "unit": "boolean"},
    "interface_status": {"description": "Interface operational status", "unit": "status"},
    "interface_speed": {"description": "Interface speed", "unit": "mbps"},
    "interface_traffic": {"description": "Interface traffic (RX/TX)", "unit": "bytes"},
    "interface_utilization": {"description": "Interface utilization", "unit": "percent"},
    "interface_errors": {"description": "Interface error counters", "unit": "count"},
    "interface_drops": {"description": "Interface drop counters", "unit": "count"},
    "port_flapping": {"description": "Port flapping detection", "unit": "event"},
    "vlan_info": {"description": "VLAN configuration and status", "unit": "vlan_list"},
    "mac_address_table": {"description": "MAC address table", "unit": "count"},
    "stp_status": {"description": "Spanning Tree Protocol status", "unit": "status"},
    "poe_status": {"description": "PoE port status and consumption", "unit": "watts"},
    "temperature": {"description": "Switch temperature", "unit": "celsius"},
    "cpu": {"description": "Switch CPU utilization", "unit": "percent"},
    "memory": {"description": "Switch memory utilization", "unit": "percent"},
    "uplink_health": {"description": "Uplink port health", "unit": "status"},
}


# ─── Generic Switch Profile (Fallback) ───────────────────────────────────

GENERIC_SWITCH_PROFILE = SwitchProfile(
    name="generic_switch",
    vendor="Generic",
    model_pattern=".*",
    testing_status="PARTIAL",
    capabilities={
        "device_availability": {"oid": "1.3.6.1.2.1.1.1.0", "method": "snmp_get"},
        "interface_status": {"oid": "1.3.6.1.2.1.2.2.1.8", "method": "snmp_walk"},  # ifOperStatus
        "interface_traffic": {"oid": "1.3.6.1.2.1.2.2.1.10", "method": "snmp_walk"},  # ifInOctets
        "interface_speed": {"oid": "1.3.6.1.2.1.2.2.1.5", "method": "snmp_walk"},  # ifSpeed
        "interface_errors": {"oid": "1.3.6.1.2.1.2.2.1.14", "method": "snmp_walk"},  # ifInErrors
        "cpu": {"oid": "1.3.6.1.2.1.25.3.3.1.2.1", "method": "snmp_get"},  # hrProcessorLoad
        "memory": {"oid": "1.3.6.1.2.1.25.2.2.0", "method": "snmp_get"},  # hrMemorySize
    },
    limitations=[
        "Only basic interface and system metrics via standard MIBs",
        "No VLAN, STP, PoE, MAC table without vendor MIBs",
        "Temperature monitoring requires vendor MIBs",
    ],
)


# ─── Profile Registry ────────────────────────────────────────────────────

class SwitchProfileRegistry:
    """Registry for switch profiles."""

    def __init__(self):
        self._profiles: Dict[str, SwitchProfile] = {}
        self._register_default_profiles()

    def _register_default_profiles(self):
        self.register(GENERIC_SWITCH_PROFILE)

    def register(self, profile: SwitchProfile) -> None:
        key = f"{profile.vendor.lower()}_{profile.name}"
        self._profiles[key] = profile

    def get(self, vendor: str, name: str) -> Optional[SwitchProfile]:
        key = f"{vendor.lower()}_{name}"
        return self._profiles.get(key)

    def find_matching(self, vendor: str, model: str, firmware: Optional[str] = None) -> Optional[SwitchProfile]:
        vendor_lower = vendor.lower()
        for key, profile in self._profiles.items():
            if vendor_lower in key.lower():
                import re
                if re.search(profile.model_pattern, model, re.IGNORECASE):
                    if firmware and profile.firmware_min:
                        if self._version_compare(firmware, profile.firmware_min) < 0:
                            continue
                    if firmware and profile.firmware_max:
                        if self._version_compare(firmware, profile.firmware_max) > 0:
                            continue
                    return profile
        return self._profiles.get("generic_generic_switch")

    def list_all(self) -> List[SwitchProfile]:
        return list(self._profiles.values())

    def _version_compare(self, v1: str, v2: str) -> int:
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


_switch_profile_registry: Optional[SwitchProfileRegistry] = None


def get_switch_profile_registry() -> SwitchProfileRegistry:
    global _switch_profile_registry
    if _switch_profile_registry is None:
        _switch_profile_registry = SwitchProfileRegistry()
    return _switch_profile_registry


# ─── End of Switch Profile Framework ─────────────────────────────────────
