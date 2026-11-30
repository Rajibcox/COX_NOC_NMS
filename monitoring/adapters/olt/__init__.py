"""
OLT Adapter Package — Phase 5

Exports OLT adapter classes, profiles, and framework.
"""

from monitoring.adapters.olt.profile import (
    OLTProfile,
    OLTProfileRegistry,
    get_olt_profile_registry,
    OLT_CAPABILITIES,
    GENERIC_OLT_PROFILE,
)

from monitoring.adapters.olt.huawei import HuaweiOLTAdapter, HUAWEI_OLT_OIDS
from monitoring.adapters.olt.vsol import VSOL_OLTAdapter, VSOL_OLT_OIDS
from monitoring.adapters.olt.generic_olt import GenericOLTAdapter

__all__ = [
    "OLTProfile",
    "OLTProfileRegistry",
    "get_olt_profile_registry",
    "OLT_CAPABILITIES",
    "GENERIC_OLT_PROFILE",
    "HuaweiOLTAdapter",
    "HUAWEI_OLT_OIDS",
    "VSOL_OLTAdapter",
    "VSOL_OLT_OIDS",
    "GenericOLTAdapter",
]
