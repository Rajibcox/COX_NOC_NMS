"""
Cisco Switch Adapter — Phase 5

Cisco Catalyst/Nexus switch monitoring using SNMP with Cisco enterprise MIBs.
Supports Catalyst 2960/3560/3750/3850/4500/6500/9000 series, Nexus series.

CRITICAL: Read-only monitoring. Unknown OIDs return UNKNOWN.
Requires validated Cisco MIB files for full VLAN/STP/PoE/MAC metrics.
"""

from typing import Optional, Dict, Any, List
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult
from monitoring.adapters.snmp import SNMPAdapter


# ─── Cisco Switch Specific OIDs (Enterprise MIB: 1.3.6.1.4.1.9) ───────────

CISCO_SWITCH_OIDS = {
    # System (CISCO-PROCESS-MIB, CISCO-MEMORY-POOL-MIB)
    "ciscoCpuUsage": "1.3.6.1.4.1.9.9.109.1.1.1.1.8.1",  # cpmCPUTotal5sec
    "ciscoMemoryUsed": "1.3.6.1.4.1.9.9.48.1.1.1.5.1",  # ciscoMemoryPoolUsed
    "ciscoMemoryFree": "1.3.6.1.4.1.9.9.48.1.1.1.6.1",  # ciscoMemoryPoolFree
    
    # Environment (CISCO-ENVMON-MIB)
    "ciscoEnvMonTemperatureStatus": "1.3.6.1.4.1.9.9.13.1.3.1.3",
    "ciscoEnvMonFanStatus": "1.3.6.1.4.1.9.9.13.1.4.1.3",
    "ciscoEnvMonSupplyStatus": "1.3.6.1.4.1.9.9.13.1.5.1.3",
    
    # VLAN (CISCO-VTP-MIB, CISCO-VLAN-MEMBERSHIP-MIB)
    "ciscoVlanName": "1.3.6.1.4.1.9.9.46.1.3.1.1.4",
    "ciscoVlanPortIslVlan": "1.3.6.1.4.1.9.9.46.1.3.1.1.2",
    
    # MAC Address Table (CISCO-MAC-ADDRESS-MIB)
    "ciscoMacAddressTable": "1.3.6.1.4.1.9.9.46.1.3.1.1.2",
    
    # STP (CISCO-STP-MIB)
    "ciscoStpPortState": "1.3.6.1.4.1.9.9.40.1.2.1.1.2",
    
    # PoE (CISCO-POE-MIB)
    "ciscoPoePortStatus": "1.3.6.1.4.1.9.9.402.1.2.1.1.1",
    "ciscoPoePortPower": "1.3.6.1.4.1.9.9.402.1.2.1.1.6",
    "ciscoPoePortCurrent": "1.3.6.1.4.1.9.9.402.1.2.1.1.7",
    "ciscoPoePortVoltage": "1.3.6.1.4.1.9.9.402.1.2.1.1.8",
    
    # CDP (CISCO-CDP-MIB) - for topology
    "ciscoCdpCacheAddress": "1.3.6.1.4.1.9.9.23.1.2.1.1.4",
    "ciscoCdpCacheDeviceId": "1.3.6.1.4.1.9.9.23.1.2.1.1.6",
    "ciscoCdpCachePortId": "1.3.6.1.4.1.9.9.23.1.2.1.1.7",
    "ciscoCdpCachePlatform": "1.3.6.1.4.1.9.9.23.1.2.1.1.8",
}


class CiscoSwitchAdapter(SNMPAdapter):
    """
    Cisco Catalyst/Nexus switch adapter using SNMP with Cisco enterprise MIBs.
    
    Supports Catalyst 2960/3560/3750/3850/4500/6500/9000, Nexus 3000/5000/7000/9000 series.
    Requires validated Cisco MIB files for full VLAN/STP/PoE/MAC metrics.
    """

    def __init__(self, connection):
        super().__init__(connection)
        self._warning_logged = False

    def _log_warning_once(self):
        if not self._warning_logged:
            self._warning_logged = True
            print("[CiscoSwitchAdapter] NOTE: Full Cisco switch metrics require "
                  "validated Cisco MIB files (CISCO-PROCESS-MIB, CISCO-ENVMON-MIB, "
                  "CISCO-POE-MIB, CISCO-MAC-ADDRESS-MIB, CISCO-STP-MIB, CISCO-VLAN-MEMBERSHIP-MIB). "
                  "Unknown OIDs will return UNKNOWN.")

    async def discover_capabilities(self) -> Dict[str, bool]:
        caps = await super().discover_capabilities()
        self._log_warning_once()
        
        # Try Cisco-specific OIDs
        cpu = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoCpuUsage"])
        if cpu is not None:
            caps["cpu"] = True
            caps["cisco_health"] = True
        
        mem_used = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoMemoryUsed"])
        mem_free = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoMemoryFree"])
        if mem_used is not None and mem_free is not None:
            caps["memory"] = True
        
        temp = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoEnvMonTemperatureStatus"])
        if temp is not None:
            caps["temperature"] = True
        
        fan = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoEnvMonFanStatus"])
        if fan is not None:
            caps["fan_status"] = True
        
        psu = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoEnvMonSupplyStatus"])
        if psu is not None:
            caps["power_supply"] = True
        
        vlan = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoVlanName"])
        if vlan is not None:
            caps["vlan_info"] = True
        
        mac = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoMacAddressTable"])
        if mac is not None:
            caps["mac_address_table"] = True
        
        stp = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoStpPortState"])
        if stp is not None:
            caps["stp_status"] = True
        
        poe = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoPoePortStatus"])
        if poe is not None:
            caps["poe_status"] = True
            caps["poe_power"] = True
        
        cdp = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoCdpCacheDeviceId"])
        if cdp is not None:
            caps["cdp_neighbors"] = True
        
        return caps

    async def collect_metrics(self) -> List[MetricResult]:
        results = await super().collect_metrics()
        device_id = self._connection.device_id
        
        # CPU
        cpu = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoCpuUsage"])
        if cpu is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="cpu",
                value=float(cpu),
                unit="percent",
                source="snmp_cisco",
            ))
        
        # Memory
        mem_used = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoMemoryUsed"])
        mem_free = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoMemoryFree"])
        if mem_used is not None and mem_free is not None:
            try:
                used = int(mem_used)
                free = int(mem_free)
                total = used + free
                usage_pct = (used / total) * 100 if total > 0 else 0
                results.append(MetricResult(
                    device_id=device_id,
                    capability="memory",
                    value=usage_pct,
                    unit="percent",
                    source="snmp_cisco",
                ))
            except (ValueError, TypeError):
                pass
        
        # Temperature
        temp = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoEnvMonTemperatureStatus"])
        if temp is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="temperature",
                value=float(temp) / 10,  # Often in tenths
                unit="celsius",
                source="snmp_cisco",
            ))
        
        # Fan
        fan = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoEnvMonFanStatus"])
        if fan is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="fan_status",
                value=int(fan),
                unit="status",
                source="snmp_cisco",
            ))
        
        # Power Supply
        psu = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoEnvMonSupplyStatus"])
        if psu is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="power_supply",
                value=int(psu),
                unit="status",
                source="snmp_cisco",
            ))
        
        # PoE
        poe_status = await self._snmp_get(CISCO_SWITCH_OIDS["ciscoPoePortStatus"])
        if poe_status is not None:
            results.append(MetricResult(
                device_id=device_id,
                capability="poe_status",
                value=poe_status,
                unit="status",
                source="snmp_cisco",
            ))
        
        return results


# ─── End of Cisco Switch Adapter ────────────────────────────────────────
