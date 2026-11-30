"""
MikroTik SNMP Adapter — Phase 4

MikroTik-specific SNMP monitoring using MikroTik enterprise MIBs.
Extends the generic SNMP adapter with MikroTik-specific OIDs.

CRITICAL: Read-only only. No device modifications.
"""

from typing import Optional, Dict, Any, List
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult
from monitoring.adapters.snmp import SNMPAdapter, SNMP_OIDS
from monitoring.adapters.mikrotik.base import MikroTikConnection


# ─── MikroTik-Specific SNMP OIDs ──────────────────────────────────────────

MIKROTIK_OIDS = {
    # MikroTik enterprise MIB (1.3.6.1.4.1.14988)
    # System
    "mtxrHealthCPU": "1.3.6.1.4.1.14988.1.1.3.1.0",
    "mtxrHealthMemoryTotal": "1.3.6.1.4.1.14988.1.1.3.2.0",
    "mtxrHealthMemoryUsed": "1.3.6.1.4.1.14988.1.1.3.3.0",
    "mtxrHealthTemperature": "1.3.6.1.4.1.14988.1.1.3.10.0",
    "mtxrHealthVoltage": "1.3.6.1.4.1.14988.1.1.3.11.0",
    
    # Interface table extensions
    "mtxrInterfaceTxDrops": "1.3.6.1.4.1.14988.1.1.1.2.1.8",
    "mtxrInterfaceRxDrops": "1.3.6.1.4.1.14988.1.1.1.2.1.9",
    
    # PPPoE
    "mtxrPppoeSessions": "1.3.6.1.4.1.14988.1.1.14.1.0",
    
    # Wireless
    "mtxrWlanSignalStrength": "1.3.6.1.4.1.14988.1.1.1.2.1.12",
    "mtxrWlanNoiseFloor": "1.3.6.1.4.1.14988.1.1.1.2.1.13",
    "mtxrWlanSNR": "1.3.6.1.4.1.14988.1.1.1.2.1.14",
    
    # Queue
    "mtxrQueueBytes": "1.3.6.1.4.1.14988.1.1.15.1.1.5",
    "mtxrQueuePackets": "1.3.6.1.4.1.14988.1.1.15.1.1.6",
    "mtxrQueueDropped": "1.3.6.1.4.1.14988.1.1.15.1.1.7",
}


class MikroTikSNMPAdapter(SNMPAdapter):
    """
    MikroTik-specific SNMP adapter extending the generic SNMP adapter.
    
    Adds MikroTik enterprise MIB support for health monitoring,
    wireless metrics, PPPoE sessions, and queue statistics.
    """

    def __init__(self, connection: MikroTikConnection):
        super().__init__(connection)

    async def discover_capabilities(self) -> Dict[str, bool]:
        """Probe device for MikroTik-specific SNMP capabilities."""
        # Get base SNMP capabilities first
        caps = await super().discover_capabilities()
        
        # Try MikroTik-specific OIDs
        mtxr_cpu = await self._snmp_get(MIKROTIK_OIDS["mtxrHealthCPU"])
        if mtxr_cpu is not None:
            caps["cpu_monitoring"] = True
            caps["mikrotik_health"] = True
        
        mtxr_mem_total = await self._snmp_get(MIKROTIK_OIDS["mtxrHealthMemoryTotal"])
        mtxr_mem_used = await self._snmp_get(MIKROTIK_OIDS["mtxrHealthMemoryUsed"])
        if mtxr_mem_total is not None and mtxr_mem_used is not None:
            caps["memory_monitoring"] = True
        
        mtxr_temp = await self._snmp_get(MIKROTIK_OIDS["mtxrHealthTemperature"])
        if mtxr_temp is not None:
            caps["temperature_monitoring"] = True
        
        mtxr_pppoe = await self._snmp_get(MIKROTIK_OIDS["mtxrPppoeSessions"])
        if mtxr_pppoe is not None:
            caps["pppoe_monitoring"] = True
        
        return caps

    async def collect_metrics(self) -> List[MetricResult]:
        """Collect MikroTik-specific metrics in addition to standard SNMP."""
        # Get base SNMP metrics first
        results = await super().collect_metrics()
        
        # Add MikroTik-specific metrics
        device_id = self._connection.device_id
        
        # CPU load
        cpu = await self._snmp_get(MIKROTIK_OIDS["mtxrHealthCPU"])
        if cpu is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="cpu_load",
                value=float(cpu),
                unit="percent",
                source="snmp_mikrotik",
            ))
        
        # Memory
        mem_total = await self._snmp_get(MIKROTIK_OIDS["mtxrHealthMemoryTotal"])
        mem_used = await self._snmp_get(MIKROTIK_OIDS["mtxrHealthMemoryUsed"])
        if mem_total is not None and mem_used is not None:
            try:
                total = int(mem_total)
                used = int(mem_used)
                usage_pct = (used / total) * 100 if total > 0 else 0
                results.append(MetricResult(
                    device_id=device_id,
                    capability="memory_usage",
                    value=usage_pct,
                    unit="percent",
                    source="snmp_mikrotik",
                ))
            except (ValueError, TypeError):
                pass
        
        # Temperature
        temp = await self._snmp_get(MIKROTIK_OIDS["mtxrHealthTemperature"])
        if temp is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="temperature",
                value=float(temp) / 10,  # MikroTik reports in tenths of degrees
                unit="celsius",
                source="snmp_mikrotik",
            ))
        
        # PPPoE sessions
        pppoe = await self._snmp_get(MIKROTIK_OIDS["mtxrPppoeSessions"])
        if pppoe is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="pppoe_sessions",
                value=int(pppoe),
                unit="count",
                source="snmp_mikrotik",
            ))
        
        return results


# ─── End of MikroTik SNMP Adapter ─────────────────────────────────────────
