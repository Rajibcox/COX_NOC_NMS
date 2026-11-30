"""
Switch Adapter Package — Phase 5

Exports switch adapter classes, profiles, and framework.
"""

from monitoring.adapters.switch.profile import (
    SwitchProfile,
    SwitchProfileRegistry,
    get_switch_profile_registry,
    SWITCH_CAPABILITIES,
    GENERIC_SWITCH_PROFILE,
)

from monitoring.adapters.switch.cisco import CiscoSwitchAdapter, CISCO_SWITCH_OIDS
from monitoring.adapters.switch.generic_switch import GenericSwitchAdapter

__all__ = [
    "SwitchProfile",
    "SwitchProfileRegistry",
    "get_switch_profile_registry",
    "SWITCH_CAPABILITIES",
    "GENERIC_SWITCH_PROFILE",
    "CiscoSwitchAdapter",
    "CISCO_SWITCH_OIDS",
    "GenericSwitchAdapter",
]
