# Device Adapter and Plugin Framework Specification — Phase 0

## 1. Adapter Interface Contract
Every device adapter must implement the following standardized interface. Adapters are registered in the `adapters` table and associated with `capability_profiles`.

### 1.1 Base Adapter Class (Python Protocol)
```python
from typing import Protocol, Optional, Dict, Any, List
from datetime import datetime

class DeviceAdapter(Protocol):
    """Standardized interface for all device adapters."""
    
    # Adapter identity
    adapter_name: str
    capability_profile_id: int  # FK to capability_profiles
    
    # Connection methods
    async def connect(self, credential_id: int) -> bool:
        """Connect to device using provided credential.
        Returns True if connection successful.
        """
        ...
    
    async def disconnect(self) -> None:
        """Graceful disconnect if connected."""
        ...
    
    # Capability detection
    async def discover_capabilities(self) -> Dict[str, bool]:
        """Probe device and return dict of supported capabilities.
        Keys are capability names from the supported_capabilities list.
        Values are booleans indicating support.
        Example: {"ping": True, "snmp": True, "cpu": True, "interface_traffic": True}
        """
        ...
    
    # Metric collection
    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect all supported metrics from the device.
        Returns dict with metric_name -> value pairs.
        """
        ...
    
    # Specific metric collections (optional, override as needed)
    async def get_cpu(self) -> Optional[float]: ...
    async def get_memory(self) -> Optional[float]: ...
    async def get_interface_status(self) -> Dict[str, Dict]: ...
    async def get_interface_traffic(self) -> Dict[str, Dict]: ...
    async def get_uptime(self) -> Optional[str]: ...
    async def get_version(self) -> Optional[str]: ...
    async def get_config(self) -> Optional[str]: ...
    
    # Operational commands (only when supported, require explicit authorization)
    async def execute_command(self, command: str, **kwargs) -> Optional[str]:
        """Execute a CLI command via SSH or RouterOS API.
        Requires explicit permission check before execution.
        """
        ...
    
    async def backup_config(self) -> Optional[str]:
        """Backup device configuration.
        Returns configuration text or None if not supported.
        """
        ...
    
    # Discovery helpers
    async def discover_interfaces(self) -> Dict[str, Any]: ...
    async def get_arp_table(self) -> Optional[List[Dict]]: ...
    async def get_routing_table(self) -> Optional[List[Dict]]: ...
```

### 1.2 Adapter Lifecycle
- **Registration:** New adapters added via Python package entry points or configured in `adapters` table.
- **Loading:** At application startup, all registered adapters are loaded dynamically.
- **Per-device assignment:** Each device references a `capability_profile_id` → `adapters.id` → specific adapter implementation.
- **Versioning:** Adapters have version numbers; compatibility checks performed on startup.

## 2. Required Adapter Implementations (Phase 1+)
The following adapter targets are required based on the platform requirements. Each is a separate Python package or module that can be installed independently.

### 2.1 MikroTik RouterOS Adapter
- **Communication methods:** RouterOS API (native), SNMP v1/v2c/v3, SSH/CLI, ICMP/Ping.
- **Supported capabilities (validated):**
  - Reachability (ICMP)
  - Uptime
  - RouterOS version
  - CPU monitoring
  - RAM monitoring
  - Storage (if supported)
  - Interface status
  - Interface traffic (RX/TX)
  - RX/TX errors and drops
  - Interface flapping detection
  - Connection tracking
  - Active PPPoE sessions
  - PPPoE session search
  - DHCP leases
  - DHCP client information
  - IP addresses
  - ARP table
  - Routing information
  - BGP peers (if supported)
  - OSPF neighbors (if supported)
  - Default routes
  - Route changes (event-based)
  - VPN status (if supported)
  - Device temperature (if supported)
  - System logs (_syslog)
  - Configuration backup (if authorized)
- **Adapter-specific considerations:**
  - Separate monitoring intervals for different metric classes (fast: reachability every 30s; slower: CPU every 5min; periodic: logs).
  - Read-only credentials for monitoring; separate explicit permissions for management actions.
  - Never expose RouterOS management interfaces directly to public internet.
  - Interface discovery via RouterOS API (not assumed).
  - Polling frequency: interface status every 30s, CPU every 2min, traffic every 30s, errors every 1min.
  - Connection tracking monitored separately.
  - DHCP lease polling every 5min (not on every poll cycle to avoid expensive operations).
  - BGP/OSPF only polled when explicitly configured.

### 2.2 Generic SNMP Adapter
- **Communication method:** SNMP v1, v2c, v3 (configurable per device).
- **Supported capabilities (standard OIDs):**
  - Ping/ICMP reachability
  - System uptime
  - CPU usage (HOST-RESOURCES-MIB)
  - Memory usage (HOST-RESOURCES-MIB)
  - Interface status (IF-MIB)
  - Interface traffic (IF-MIB ifOutIfInOctets)
  - Interface errors/drops (IF-MIB ifOutErrors, ifOutDiscards)
  - Interface utilization (calculated from traffic samples)
  - Temperature (ifIndex-based OIDs from vendor MIBs)
  - Power status (if supported by UPS-MIB or vendor specific)
  - Fan status (if supported)
  - Device model/description (sysDescr)
  - Firmware version (sysObjectID + vendor-specific)
  - DNS resolution (via SNMP or external)
- **SNMP port support:** Custom UDP ports configurable per device (default 161).
- **SNMP version per-device:** v1, v2c, or v3 configurable per device.
- **Timeout and retries:** Per-device configuration (default: 3 retries, 2s timeout).
- **MIB/OID profiles:** Vendor-specific MIBs loaded when available; standard OIDs used as fallback.
- **Unknown OID handling:** Report as `UNKNOWN`; never fabricate values.
- **Performance:** Batch GET requests where supported; avoid individual GETBULK for large interfaces counts unless needed.

### 2.3 Huawei OLT Adapter
- **Communication method:** SNMP v2c/v3 (vendor-specific MIBs), optionally CLI.
- **Supported capabilities (subject to validated MIB support):**
  - OLT reachability
  - CPU monitoring
  - RAM monitoring
  - Temperature
  - Power supply status
  - Fan status
  - PON port status (enabled/disabled)
  - PON utilization (bandwidth usage)
  - PON bandwidth (total allocated)
  - ONU/ONT registration status
  - ONU/ONT online/offline status
  - ONU/ONT optical RX power
  - ONU/ONT optical TX power
  - Optical threshold events (LOS, high/low thresholds)
  - LOS (Loss of Signal) events
  - PON failures
  - ONT disconnection events
  - ONT registration changes
  - PON port errors
- **Vendor MIB requirements:** Requires validated Huawei MIB files (e.g., from FSAN, vendor website).
- **Profile framework:** Each Huawei OLT model/firmware combination has a profile with validated OIDs.
- **MIB import:** Administrators can import validated MIB files via web interface.
- **Unknown OID handling:** Report as `UNKNOWN`; never fabricated.

### 2.4 VSOL OLT Adapter
- **Similar framework** to Huawei OLT adapter with vendor-specific MIB profiles.
- **Supported capabilities** subject to validated VSOL MIBs.
- **Profile framework** for different VSOL OLT models and firmware versions.

### 2.5 BDCOM OLT Adapter
- **Vendor-specific MIB support.**
- **Core OLT metrics** as per generic OLT requirements.

### 2.6 DBC OLT Adapter
- **Vendor-specific MIB support.**
- **Core OLT metrics** as per generic OLT requirements.

### 2.7 C-DATA OLT Adapter
- **Vendor-specific MIB support.**
- **Core OLT metrics** as per generic OLT requirements.

### 2.8 ECOM OLT Adapter
- **Vendor-specific MIB support.**
- **Core OLT metrics** as per generic OLT requirements.

### 2.9 Generic OLT Adapter
- **Fallback adapter** for OLT devices not covered by vendor-specific adapters.
- **Relies on:** Generic SNMP adapter with OLT-specific MIB probing.
- **Capabilities:** Same as generic SNMP but with OLT OID identification heuristics.

### 2.10 Huawei Switches Adapter
- **Communication:** SNMP v2c/v3.
- **Supported capabilities:**
  - Device availability
  - Interface status
  - Interface speed
  - Interface traffic
  - Interface utilization
  - Errors and drops
  - Port flapping detection
  - VLAN information (802.1Q)
  - MAC address tables
  - STP status
  - PoE status and consumption (if supported)
  - Temperature
  - CPU
  - Memory

### 2.11 D-Link Switches Adapter
- **Communication:** SNMP v2c/v3.
- **Supported capabilities:** Similar to Huawei switches adapter with D-Link MIB support.

### 2.12 Ruijie Switches Adapter
- **Communication:** SNMP v2c/v3.
- **Supported capabilities:** Similar framework with Ruijie-specific OIDs.

### 2.13 TP-Link Switches Adapter
- **Communication:** SNMP v2c/v3.
- **Supported capabilities:** Similar framework with TP-Link MIBs.

### 2.14 Cisco Switches Adapter
- **Communication:** SNMP v2c/v3.
- **Supported capabilities:**
  - Device availability
  - Interface status
  - Interface speed
  - Interface traffic
  - Interface utilization
  - Errors and drops
  - Port flapping
  - VLAN information (802.1Q)
  - MAC address tables
  - STP status
  - PoE status and consumption (CISCO-POE-MIB)
  - Temperature (CISCO-ENVIRONMENT-MIB)
  - CPU (CISCO-PROCESS-MIB)
  - Memory

### 2.15 MikroTik Switches Adapter
- **Communication:** RouterOS API, SNMP v2c/v3, ICMP.
- **Supported capabilities:**
  - Reachability
  - Uptime
  - RouterOS version
  - CPU
  - RAM
  - Interface status
  - Interface traffic
  - RX/TX errors and drops
  - Interface flapping
  - VLAN information
  - STP status
  - PoE status and consumption (if supported)

### 2.16 Generic Switches Adapter
- **Fallback** for switch devices not covered by vendor-specific adapters.
- **Relies on:** Generic SNMP adapter with switch-specific OID heuristics.

## 3. Adapter Compatibility Registry
Every adapter package declares a compatibility registry entry with:
- Vendor
- Model
- Firmware range
- Protocol (SNMP version, API type)
- Supported capabilities (validated list)
- Validated metrics (what has been tested)
- Required MIB/OID profile
- Testing status (TESTED, UNSUPPORTED, NOT_TESTED)
- Limitations (known gaps)

Administrators can view and manage adapter compatibility through the web interface.
New adapter packages installable independently via plugin system.
Plugin installation includes validation and compatibility checks.
Untrusted plugins cannot execute arbitrary code without administrator authorization.

## 4. Plugin Framework
- **Entry points:** Python package entry points (`console_scripts` or `fastapi_adapters`) for discovered adapters.
- **Installation:** pip install of adapter package; registration happens at startup.
- **Validation:** On startup, each adapter's compatibility registry is checked against installed devices.
- **Security:** Adapters execute within the application process with sandboxing considerations; no arbitrary code execution from plugin code.
- **Update:** Adapters can be updated independently via pip; database entries updated on next startup.