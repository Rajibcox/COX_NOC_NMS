"""
Generic Switch Adapter — Phase 5

Fallback adapter for switch devices not covered by vendor-specific adapters.
Uses standard SNMP MIBs (IF-MIB, HOST-RESOURCES-MIB) for basic switch monitoring.

CRITICAL: Read-only monitoring. Limited to standard MIBs.
"""

from typing import Optional, Dict, Any, List
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult
from monitoring.adapters.snmp import SNMPAdapter


class GenericSwitchAdapter(SNMPAdapter):
    """
    Generic switch adapter using standard SNMP MIBs.
    
    Provides basic switch monitoring without vendor-specific MIBs:
    - Interface status, traffic, errors
    - CPU, memory (HOST-RESOURCES-MIB)
    - Basic system info
    
    For VLAN, STP, PoE, MAC table, temperature — use vendor-specific adapters.
    """

    def __init__(self, connection):
        super().__init__(connection)

    async def discover_capabilities(self) -> Dict[str, bool]:
        """Probe device for generic switch capabilities."""
        caps = await super().discover_capabilities()
        
        # Try basic switch detection
        sys_descr = await self._snmp_get("1.3.6.1.2.1.1.1.0")
        if sys_descr and ("switch" in sys_descr.lower() or "catalyst" in sys_descr.lower() or "nexus" in sys_descr.lower()):
            caps["switch_identified"] = True
        
        # Interface table availability
        if_number = await self._snmp_get("1.3.6.1.2.1.2.1.0")
        if if_number is not None:
            caps["interface_monitoring"] = True
            caps["interface_traffic"] = True
            caps["interface_speed"] = True
            caps["interface_errors"] = True
        
        return caps

    async def collect_metrics(self) -> List[MetricResult]:
        """Collect basic switch metrics using standard MIBs."""
        results = await super().collect_metrics()
        
        device_id = self._connection.device_id
        
        # System description
        sys_descr = await self._snmp_get("1.3.6.1.2.1.1.1.0")
        if sys_descr:
            results.append(MetricResult(
                device_id=device_id,
                capability="switch_identified",
                value=sys_descr[:100],
                source="snmp_generic",
            ))
        
        # System uptime
        sys_uptime = await self._snmp_get("1.3.6.1.2.1.1.3.0")
        if sys_uptime is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="uptime",
                value=sys_uptime,
                unit="centiseconds",
                source="snmp_generic",
            ))
        
        # CPU (HOST-RESOURCES-MIB)
        cpu = await self._snmp_get("1.3.6.1.2.1.25.3.3.1.2.1")
        if cpu is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="cpu",
                value=float(cpu),
                unit="percent",
                source="snmp_generic",
            ))
        
        # Memory (HOST-RESOURCES-MIB)
        mem = await self._snmp_get("1.3.6.1.2.1.25.2.2.0")
        if mem is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="memory",
                value=float(mem) / 1024,  # KB to MB
                unit="MB",
                source="snmp_generic",
            ))
        
        return results


# ─── End of Generic Switch Adapter ──────────────────────────────────────
