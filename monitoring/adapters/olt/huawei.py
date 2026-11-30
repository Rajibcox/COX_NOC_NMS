"""
Huawei OLT Adapter — Phase 5

Huawei OLT monitoring using SNMP with Huawei enterprise MIBs.
Supports MA5600, MA5700, MA5800 series with VRP5/VRP8 firmware.

CRITICAL: Read-only monitoring. Unknown OIDs return UNKNOWN.
Requires validated Huawei MIB files for full PON/ONU metrics.
"""

from typing import Optional, Dict, Any, List
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult
from monitoring.adapters.snmp import SNMPAdapter
from monitoring.adapters.olt.profile import OLTProfile, OLTProfileRegistry, get_olt_profile_registry


# ─── Huawei OLT Specific OIDs (Enterprise MIB: 1.3.6.1.4.1.2011) ─────────

HUAWEI_OLT_OIDS = {
    # System
    "hwCpuUsage": "1.3.6.1.4.1.2011.6.3.4.1.1.0",
    "hwMemoryUsage": "1.3.6.1.4.1.2011.6.3.5.1.1.0",
    "hwTemperature": "1.3.6.1.4.1.2011.6.3.1.1.1.0",
    "hwPowerSupplyStatus": "1.3.6.1.4.1.2011.6.3.2.1.1",
    "hwFanStatus": "1.3.6.1.4.1.2011.6.3.3.1.1",
    
    # PON Port (GPON)
    "hwPonPortStatus": "1.3.6.1.4.1.2011.5.25.31.1.1.1.1",
    "hwPonPortRxPower": "1.3.6.1.4.1.2011.5.25.31.1.1.1.3",
    "hwPonPortTxPower": "1.3.6.1.4.1.2011.5.25.31.1.1.1.4",
    "hwPonPortUtilization": "1.3.6.1.4.1.2011.5.25.31.1.1.1.5",
    
    # ONU/ONT
    "hwOnuStatus": "1.3.6.1.4.1.2011.5.25.31.1.2.1.1",
    "hwOnuRxPower": "1.3.6.1.4.1.2011.5.25.31.1.2.1.3",
    "hwOnuTxPower": "1.3.6.1.4.1.2011.5.25.31.1.2.1.4",
    "hwOnuDistance": "1.3.6.1.4.1.2011.5.25.31.1.2.1.5",
    "hwOnuLastDownCause": "1.3.6.1.4.1.2011.5.25.31.1.2.1.6",
    "hwOnuLastDownTime": "1.3.6.1.4.1.2011.5.25.31.1.2.1.7",
    
    # PON Statistics
    "hwPonIfInOctets": "1.3.6.1.4.1.2011.5.25.31.1.3.1.1",
    "hwPonIfOutOctets": "1.3.6.1.4.1.2011.5.25.31.1.3.1.2",
    "hwPonIfInErrors": "1.3.6.1.4.1.2011.5.25.31.1.3.1.3",
    "hwPonIfOutErrors": "1.3.6.1.4.1.2011.5.25.31.1.3.1.4",
    "hwPonIfInDiscards": "1.3.6.1.4.1.2011.5.25.31.1.3.1.5",
    "hwPonIfOutDiscards": "1.3.6.1.4.1.2011.5.25.31.1.3.1.6",
    
    # LOS Events
    "hwLosEventCount": "1.3.6.1.4.1.2011.5.25.31.1.4.1.0",
}


class HuaweiOLTAdapter(SNMPAdapter):
    """
    Huawei OLT adapter using SNMP with Huawei enterprise MIBs.
    
    Supports MA5600, MA5700, MA5800 series with VRP5/VRP8+ firmware.
    Requires validated Huawei MIB files for full PON/ONU metrics.
    """

    def __init__(self, connection: AdapterConnection):
        super().__init__(connection)
        self._profile: Optional[OLTProfile] = None

    async def connect(self) -> bool:
        """Connect and load Huawei profile."""
        connected = await super().connect()
        if connected:
            self._profile = self._load_huawei_profile()
        return connected

    def _load_huawei_profile(self) -> Optional[OLTProfile]:
        """Load the appropriate Huawei OLT profile."""
        registry = get_olt_profile_registry()
        # Try to find matching profile based on device info
        return registry.find_matching("Huawei", "MA", None)

    async def discover_capabilities(self) -> Dict[str, bool]:
        """Probe device for Huawei-specific OLT capabilities."""
        caps = await super().discover_capabilities()
        
        # Try Huawei-specific OIDs
        cpu = await self._snmp_get(HUAWEI_OLT_OIDS["hwCpuUsage"])
        if cpu is not None:
            caps["olt_cpu"] = True
            caps["huawei_health"] = True
        
        mem = await self._snmp_get(HUAWEI_OLT_OIDS["hwMemoryUsage"])
        if mem is not None:
            caps["olt_memory"] = True
        
        temp = await self._snmp_get(HUAWEI_OLT_OIDS["hwTemperature"])
        if temp is not None:
            caps["olt_temperature"] = True
        
        psu = await self._snmp_get(HUAWEI_OLT_OIDS["hwPowerSupplyStatus"])
        if psu is not None:
            caps["olt_power_supply"] = True
        
        fan = await self._snmp_get(HUAWEI_OLT_OIDS["hwFanStatus"])
        if fan is not None:
            caps["olt_fan_status"] = True
        
        pon_status = await self._snmp_get(HUAWEI_OLT_OIDS["hwPonPortStatus"])
        if pon_status is not None:
            caps["pon_port_status"] = True
            caps["pon_utilization"] = True
            caps["pon_bandwidth"] = True
        
        onu_status = await self._snmp_get(HUAWEI_OLT_OIDS["hwOnuStatus"])
        if onu_status is not None:
            caps["onu_registration"] = True
            caps["onu_online_status"] = True
            caps["onu_optical_rx"] = True
            caps["onu_optical_tx"] = True
        
        los = await self._snmp_get(HUAWEI_OLT_OIDS["hwLosEventCount"])
        if los is not None:
            caps["los_events"] = True
        
        return caps

    async def collect_metrics(self) -> List[MetricResult]:
        """Collect Huawei-specific OLT metrics."""
        # Get base SNMP metrics first
        results = await super().collect_metrics()
        
        device_id = self._connection.device_id
        
        # CPU
        cpu = await self._snmp_get(HUAWEI_OLT_OIDS["hwCpuUsage"])
        if cpu is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="olt_cpu",
                value=float(cpu),
                unit="percent",
                source="snmp_huawei",
            ))
        
        # Memory
        mem = await self._snmp_get(HUAWEI_OLT_OIDS["hwMemoryUsage"])
        if mem is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="olt_memory",
                value=float(mem),
                unit="percent",
                source="snmp_huawei",
            ))
        
        # Temperature
        temp = await self._snmp_get(HUAWEI_OLT_OIDS["hwTemperature"])
        if temp is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="olt_temperature",
                value=float(temp) / 10,  # Often in tenths of degrees
                unit="celsius",
                source="snmp_huawei",
            ))
        
        # Power Supply
        psu = await self._snmp_get(HUAWEI_OLT_OIDS["hwPowerSupplyStatus"])
        if psu is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="olt_power_supply",
                value=int(psu),
                unit="status",
                source="snmp_huawei",
            ))
        
        # Fan
        fan = await self._snmp_get(HUAWEI_OLT_OIDS["hwFanStatus"])
        if fan is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="olt_fan_status",
                value=int(fan),
                unit="status",
                source="snmp_huawei",
            ))
        
        # LOS Events
        los = await self._snmp_get(HUAWEI_OLT_OIDS["hwLosEventCount"])
        if los is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="los_events",
                value=int(los),
                unit="count",
                source="snmp_huawei",
            ))
        
        # PON Port Status (table walk - simplified)
        # In practice, would walk the PON port table
        # Here we just check if the OID is accessible
        pon_status = await self._snmp_get(HUAWEI_OLT_OIDS["hwPonPortStatus"])
        if pon_status is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="pon_port_status",
                value=pon_status,
                unit="status",
                source="snmp_huawei",
                metadata={"note": "PON port table walk required for full details"},
            ))
        
        # ONU Registration (table walk - simplified)
        onu_status = await self._snmp_get(HUAWEI_OLT_OIDS["hwOnuStatus"])
        if onu_status is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="onu_registration",
                value=onu_status,
                unit="count",
                source="snmp_huawei",
                metadata={"note": "ONU table walk required for full details"},
            ))
        
        return results


# ─── End of Huawei OLT Adapter ──────────────────────────────────────────
