"""
VSOL OLT Adapter — Phase 5

VSOL OLT monitoring using SNMP with VSOL enterprise MIBs.
Supports VSOL GPON/EPON OLT series.

CRITICAL: Read-only monitoring. Unknown OIDs return UNKNOWN.
Requires validated VSOL MIB files for full PON/ONU metrics.
"""

from typing import Optional, Dict, Any, List
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult
from monitoring.adapters.snmp import SNMPAdapter


# ─── VSOL OLT Specific OIDs (Enterprise MIB - vendor specific) ────────────

# VSOL OIDs are vendor-specific and require validated MIB files
# These are placeholder OIDs - MUST be replaced with validated VSOL MIB OIDs
VSOL_OLT_OIDS = {
    # System
    "vsolCpuUsage": "1.3.6.1.4.1.XXXXX.1.1.1.0",  # REPLACE with validated OID
    "vsolMemoryUsage": "1.3.6.1.4.1.XXXXX.1.1.2.0",  # REPLACE with validated OID
    "vsolTemperature": "1.3.6.1.4.1.XXXXX.1.1.3.0",  # REPLACE with validated OID
    
    # PON Port
    "vsolPonPortStatus": "1.3.6.1.4.1.XXXXX.2.1.1.1",  # REPLACE
    "vsolPonPortRxPower": "1.3.6.1.4.1.XXXXX.2.1.1.2",  # REPLACE
    "vsolPonPortTxPower": "1.3.6.1.4.1.XXXXX.2.1.1.3",  # REPLACE
    
    # ONU/ONT
    "vsolOnuStatus": "1.3.6.1.4.1.XXXXX.3.1.1.1",  # REPLACE
    "vsolOnuRxPower": "1.3.6.1.4.1.XXXXX.3.1.1.2",  # REPLACE
    "vsolOnuTxPower": "1.3.6.1.4.1.XXXXX.3.1.1.3",  # REPLACE
    "vsolOnuDistance": "1.3.6.1.4.1.XXXXX.3.1.1.4",  # REPLACE
    
    # PON Statistics
    "vsolPonIfInOctets": "1.3.6.1.4.1.XXXXX.4.1.1.1",  # REPLACE
    "vsolPonIfOutOctets": "1.3.6.1.4.1.XXXXX.4.1.1.2",  # REPLACE
    "vsolPonIfInErrors": "1.3.6.1.4.1.XXXXX.4.1.1.3",  # REPLACE
    "vsolPonIfOutErrors": "1.3.6.1.4.1.XXXXX.4.1.1.4",  # REPLACE
    
    # LOS Events
    "vsolLosEventCount": "1.3.6.1.4.1.XXXXX.5.1.1.0",  # REPLACE
}


class VSOL_OLTAdapter(SNMPAdapter):
    """
    VSOL OLT adapter using SNMP with VSOL enterprise MIBs.
    
    Supports VSOL GPON/EPON OLT series.
    Requires validated VSOL MIB files for full PON/ONU metrics.
    
    NOTICE: All OIDs above are PLACEHOLDERS and MUST be replaced with
    validated VSOL MIB OIDs before use. Unknown OIDs return UNKNOWN.
    """

    def __init__(self, connection):
        super().__init__(connection)
        self._warning_logged = False

    def _log_warning_once(self):
        """Log the OID placeholder warning once."""
        if not self._warning_logged:
            self._warning_logged = True
            print("[VSOL_OLTAdapter] WARNING: VSOL OLT OIDs are placeholders. "
                  "Replace with validated VSOL MIB OIDs before use. "
                  "Unknown OIDs will return UNKNOWN.")

    async def discover_capabilities(self) -> dict:
        """Probe device for VSOL-specific OLT capabilities."""
        caps = await super().discover_capabilities()
        self._log_warning_once()
        
        # Try VSOL-specific OIDs (will likely return UNKNOWN)
        try:
            cpu = await self._snmp_get(VSOL_OLT_OIDS["vsolCpuUsage"])
            if cpu is not None:
                caps["olt_cpu"] = True
        except Exception:
            pass
        
        return caps

    async def collect_metrics(self):
        """Collect VSOL-specific OLT metrics."""
        self._log_warning_once()
        results = await super().collect_metrics()
        
        device_id = self._connection.device_id
        
        # These will return UNKNOWN since OIDs are placeholders
        # In production, replace with validated VSOL MIB OIDs
        
        # CPU (placeholder)
        cpu = await self._snmp_get(VSOL_OLT_OIDS["vsolCpuUsage"])
        if cpu is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="olt_cpu",
                value=float(cpu),
                unit="percent",
                source="snmp_vsol",
            ))
        
        # Temperature (placeholder)
        temp = await self._snmp_get(VSOL_OLT_OIDS["vsolTemperature"])
        if temp is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="olt_temperature",
                value=float(temp) / 10,
                unit="celsius",
                source="snmp_vsol",
            ))
        
        return results


# ─── End of VSOL OLT Adapter ────────────────────────────────────────────
