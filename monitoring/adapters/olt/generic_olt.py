"""
Generic OLT Adapter — Phase 5

Fallback adapter for OLT devices not covered by vendor-specific adapters.
Uses standard SNMP MIBs for basic OLT monitoring.

CRITICAL: Read-only monitoring. Limited to standard MIBs.
"""

from typing import Optional, Dict, Any, List
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult
from monitoring.adapters.snmp import SNMPAdapter
from monitoring.adapters.olt.profile import get_olt_profile_registry


class GenericOLTAdapter(SNMPAdapter):
    """
    Generic OLT adapter using standard SNMP MIBs.
    
    Provides basic OLT monitoring without vendor-specific MIBs.
    For full PON/ONU metrics, use vendor-specific adapters.
    """

    def __init__(self, connection):
        super().__init__(connection)

    async def discover_capabilities(self) -> Dict[str, bool]:
        """Probe device for generic OLT capabilities."""
        caps = await super().discover_capabilities()
        
        # Try basic OLT detection
        sys_descr = await self._snmp_get("1.3.6.1.2.1.1.1.0")
        if sys_descr and ("olt" in sys_descr.lower() or "gpon" in sys_descr.lower() or "epon" in sys_descr.lower()):
            caps["olt_reachability"] = True
            caps["olt_identified"] = True
        
        return caps

    async def collect_metrics(self) -> List[MetricResult]:
        """Collect basic OLT metrics using standard MIBs."""
        results = await super().collect_metrics()
        
        device_id = self._connection.device_id
        
        # System description (to identify OLT type)
        sys_descr = await self._snmp_get("1.3.6.1.2.1.1.1.0")
        if sys_descr:
            results.append(MetricResult(
                device_id=device_id,
                capability="olt_identified",
                value=sys_descr[:100],
                source="snmp_generic",
            ))
        
        # Basic system metrics
        sys_uptime = await self._snmp_get("1.3.6.1.2.1.1.3.0")
        if sys_uptime is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="uptime",
                value=sys_uptime,
                unit="centiseconds",
                source="snmp_generic",
            ))
        
        return results


# ─── End of Generic OLT Adapter ──────────────────────────────────────────
