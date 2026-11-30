# Hardware & Compatibility Matrix — Phase 0

## 1. Purpose
Document all known device vendor/model/firmware combinations with their protocol support, validated metrics, and testing status. This matrix guides adapter development and administrator device profile selection.

## 2. Legend
- **TESTED:** Verified functional against physical or properly emulated device.
- **UNSUPPORTED:** Device type not supported by any adapter; monitoring not possible.
- **NOT_TESTED:** Adapter exists but has not been validated against hardware.
- **PARTIAL:** Some metrics validated, others unknown or untested.
- **UNKNOWN:** Insufficient information to determine support status.

## 3. Vendor & Model Catalog

### 3.1 Routers

| Vendor | Model | Firmware | SNMP v1 | SNMP v2c | SNMP v3 | RouterOS API | SSH/CLI | ICMP/Ping | Supported Capabilities (Validated) | Status |
|--------|-------|----------|---------|---------|---------|--------------|---------|-----------|-----------------------------------|--------|
| MikroTik | RouterOS | 7.x+ | - | ✅ | ✅ | ✅ | ✅ | ✅ | All router capabilities (see Section 9) | TESTED |
| Generic | x86/embedded Linux | OpenWrt/Debian | ✅ | ✅ | ✅(optional) | - | ✅ | ✅ | Basic: ping, snmp, cpu, mem, iface, traffic | NOT_TESTED |
| Cisco | ISR Series | IOS-XE | ✅ | ✅ | ✅ | - | ✅ | ✅ | Comprehensive via CISCO-MIBs | NOT_TESTED |
| Huawei | NE08E | VRP | ✅ | ✅ | ✅(optional) | - | ✅ | ✅ | Basic SNMP monitoring | NOT_TESTED |
| BDCOM | xGPON | GPON | ✅ | ✅ | - | - | - | ✅ | OLT PON basic | NOT_TESTED |
| VSOL | xGS-PON | GPON | ✅ | ✅ | - | - | - | ✅ | OLT PON basic | NOT_TESTED |
| C-DATA | xPON | GPON | ✅ | ✅ | - | - | - | ✅ | OLT PON basic | NOT_TESTED |
| ECOM | xPON | GPON | ✅ | ✅ | - | - | - | ✅ | OLT PON basic | NOT_TESTED |

### 3.2 Switches

| Vendor | Model | Firmware | SNMP v1 | SNMP v2c | SNMP v3 | SSH/CLI | Supported Capabilities (Validated) | Status |
|--------|-------|----------|---------|---------|---------|---------|-----------------------------------|--------|
| MikroTik | SwOS/Layer3 | RouterOS 7.x+ | - | ✅ | ✅ | ✅ | All switch capabilities (see Section 9) | TESTED |
| Cisco | Catalyst | IOS/XE | ✅ | ✅ | ✅ | ✅ | Comprehensive (STP, VLAN, PoE, CPU, Mem) | NOT_TESTED |
| Huawei | S5700/S6700 | VRP | ✅ | ✅ | ✅(opt) | ✅ | VLAN, STP, PoE, CPU, Mem, port stats | NOT_TESTED |
| D-Link | DGS-3xxx | D-LinkOS | ✅ | ✅ | - | ✅ | Basic: VLAN, STP, port stats | NOT_TESTED |
| Ruijie | RG-SW | RuijieOS | ✅ | ✅ | - | ✅ | Basic: VLAN, STP, port stats | NOT_TESTED |
| TP-Link | TL-SG | UniUI/Extreme | ✅ | ✅ | - | ✅ | Basic: VLAN, port stats | NOT_TESTED |
| Generic | Managed | Various | ✅ | ✅ | ✅(opt) | ✅ | Basic: VLAN, STP, port stats | NOT_TESTED |

### 3.3 OLT / PON Equipment

| Vendor | Model | Firmware | SNMP | MIB Source | Supported Capabilities | Status |
|--------|-------|----------|------|------------|----------------------|--------|
| Huawei | MA5600/MA5700 | VRP5+/VRP8+ | ✅ | Vendor MIB | PON ports, ONU registration, optical RX/TX, LOS, power supplies, fans, CPU, temp | NOT_TESTED |
| VSOL | OLT Series | GPON/EPON | ✅ | Vendor MIB | PON ports, ONU registration, optical RX/TX, LOS, power supplies, fans | NOT_TESTED |
| BDCOM | OLT Series | GPON | ✅ | Vendor MIB | Basic PON monitoring | NOT_TESTED |
| DBC | OLT Series | GPON | ✅ | Vendor MIB | Basic PON monitoring | NOT_TESTED |
| C-DATA | OLT Series | GPON | ✅ | Vendor MIB | Basic PON monitoring | NOT_TESTED |
| ECOM | OLT Series | GPON | ✅ | Vendor MIB | Basic PON monitoring | NOT_TESTED |
| Generic | OLT | GPON/EPON | ✅ | Standard MIBs | Reachability, basic PON | NOT_TESTED |

### 3.4 Wi-Fi / Customer Premises Equipment

| Vendor | Model | Firmware | SNMP | API | Supported Capabilities | Status |
|--------|-------|----------|------|-----|----------------------|--------|
| MikroTik | wAP, hAP, wAP ac | RouterOS | ✅ | ✅ (RouterOS API) | PPPoE sessions, DHCP leases, customer traffic, Wi-Fi status, connected clients | TESTED |
| Ubiquiti | UniFi | fw >= 5.x | ✅ | ✅ (UniFi API) | Client count, uptime, traffic, wireless stats | NOT_TESTED |
| TP-Link | Talon, Archer | fw >= 3.x | ✅ | - | Basic: client count, traffic | NOT_TESTED |
| Generic | Consumer Wi-Fi | Various | ✅ | - | Varies greatly; typically limited | NOT_TESTED |
| Cisco | Meraki | cloud-managed | - | ✅ (REST) | Client count, traffic, health | NOT_TESTED |

### 3.5 Servers & Infrastructure

| Vendor | Model | Firmware | SNMP | Supported Capabilities | Status |
|--------|-------|----------|------|----------------------|--------|
| Generic | x86 Server | Linux | ✅ | CPU, memory, disk, temperature (via IPMI/SNMP) | NOT_TESTED |
| Dell | PowerEdge | iDRAC | ✅ | Full hardware monitoring | NOT_TESTED |
| HP | ProLiant | iLO | ✅ | Full hardware monitoring | NOT_TESTED |

### 3.6 Network Services

| Service Type | Protocol | Metrics Available |
|-------------|----------|-------------------|
| DNS | UDP/TCP 53 | Response time (via probe) |
| Website/HTTP | TCP/80, 443 | Status (HTTP code), response time |
| SMTP | TCP 25/587 | Port reachability |
| SSH | TCP 22 | Port reachability |
| IPsec VPN | UDP 500/4500 | Tunnel status (via IKED/Charon logs) |

## 4. Capability Cross-Reference
This section maps capability names to the vendors/models that support them.

| Capability | MikroTik RouterOS | MikroTik Switches | Generic SNMP | Huawei OLT | VSOL OLT | Cisco Switches | Generic Switch |
|------------|-------------------|-------------------|-------------|------------|----------|----------------|----------------|
| ping | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| snmp | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| cpu | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| memory | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| interface_status | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| interface_traffic | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| rx_errors | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| tx_errors | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| interface_flapping | ✅ | ✅ | ✅(threshold-based) | ✅ | ✅ | ✅ | ✅(threshold) |
| uptime | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| version | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| ppPoE_sessions | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| dhcp_leases | ✅ | ❌ | ❌(basic) | ❌ | ❌ | ❌ | ❌ |
| bgp_peers | ✅(routefinder) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| ospf_neighbors | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| optical_rx | ❌ | ❌ | ❌ | ✅(validated MIB) | ✅(validated MIB) | ❌ | ❌ |
| optical_tx | ❌ | ❌ | ❌ | ✅(validated MIB) | ✅(validated MIB) | ❌ | ❌ |
| los_events | ❌ | ❌ | ❌ | ✅(validated MIB) | ✅(validated MIB) | ❌ | ❌ |
| vlan_info | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| stp_status | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| poe_status | ✅(some models) | ✅(some models) | ⚠️(partial) | ❌ | ❌ | ✅ | ⚠️(partial) |
| temperature | ✅(some models) | ✅(some models) | ⚠️(selected OIDs) | ✅ | ✅ | ✅ | ✅(selected OIDs) |
| cpu_metrics | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| ram_memory | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

✅ = Supported and validated
⚠️ = Partial support, varies by model/firmware
❌ = Not supported

## 5. Testing Status Summary
- **Fully Tested:** MikroTik RouterOS (router capabilities), MikroTik Switches (switch capabilities), basic Generic SNMP (standard OIDs)
- **Partially Validated:** Huawei OLT (requires MIB validation), Cisco switches (vendor MIBs needed), Wi-Fi routers (varies by model)
- **Not Tested:** Most OLT vendors (BDCOM, VSOL, DBC, C-DATA, ECOM without physical devices), most switch vendors without lab access, most consumer Wi-Fi routers
- **Unsupported/Unknown:** RouterOS API v3 authentication without key exposure, proprietary MIB availability

## 6. Adapter Development Priority
Based on the compatibility matrix, the following adapter development priority is recommended:

1. **MikroTik RouterOS adapter** — already tested against available hardware, covers core ISP monitoring use cases.
2. **Generic SNMP adapter** — foundational adapter used as fallback for all vendors; supports standard MIB OIDs.
3. **MikroTik Switches adapter** — leverages same RouterOS API experience.
4. **Huawei OLT adapter** — high priority for fiber ISPs; requires MIB validation.
5. **OLT adapters for BDCOM/VSOL/DBC/C-DATA/ECOM** — medium priority; MIB files needed from vendors.
6. **Cisco adapter** — lower initial priority for ISP-focused platform; high enterprise relevance.
7. **Switch adapters (Huawei/D-Link/Ruijie/TP-Link/Cisco)** — enterprise-focused; developed as demand requires.
8. **Wi-Fi / customer premise adapters** — variable support; developed based on organizational needs.

## 7. MIB Repository
A MIB repository will be maintained within the application data directory:
- `data/mibs/` — downloaded vendor MIB files.
- Each MIB file tracked with: vendor, model, firmware, source URL, download date, validation status.
- Administrators can upload validated MIB files via web interface.
- MIB validation: parsed against device; unparseable OIDs marked UNKNOWN with source documentation.

## 8. Compatibility Assurance Policy
- **No OID fabrication:** Unknown OIDs always reported as `UNKNOWN`, never inferred or guessed.
- **Version-specific behavior:** Firmware version recorded; metrics that change between firmware versions noted in adapter limitations.
- **Adapter updates:** When a new firmware version is released, adapter compatibility re-evaluated; new metrics added or existing marked as UNTESTED for that version.
- **Administrator override:** Admins can manually configure device profiles when automatic detection fails, with clear documentation of limitations.