"""
MikroTik RouterOS Adapter Base — Phase 4

Base classes for MikroTik-specific monitoring adapters.
Supports RouterOS API, SNMP, and SSH/CLI communication methods.

CRITICAL: Read-only default mode. No automatic device modifications.
"""

from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from dataclasses import dataclass
import asyncio

from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult


@dataclass
class MikroTikConnection(AdapterConnection):
    """Extended connection config for MikroTik devices."""
    # Protocol: "routeros_api", "snmp_v2c", "snmp_v3", "ssh", "icmp"
    protocol: str = "routeros_api"
    host: str = ""
    
    # RouterOS API specific
    api_port: int = 8728
    api_ssl_port: int = 8729
    use_ssl: bool = False
    
    # SSH specific
    ssh_port: int = 22
    ssh_username: str = "admin"
    
    # Credentials (encrypted references)
    api_username: Optional[str] = None
    api_password: Optional[str] = None
    ssh_password: Optional[str] = None
    ssh_key_path: Optional[str] = None
    
    # SNMP specific
    snmp_community: Optional[str] = None
    snmp_v3_user: Optional[str] = None
    snmp_v3_auth_key: Optional[str] = None
    snmp_v3_priv_key: Optional[str] = None
    snmp_v3_auth_proto: str = "SHA"  # MD5 or SHA
    snmp_v3_priv_proto: str = "AES"  # DES or AES


class MikroTikBaseAdapter(DeviceAdapter):
    """
    Base class for MikroTik adapters providing common functionality.
    
    Child classes implement specific protocols:
    - MikroTikAPIAdapter: RouterOS API (native)
    - MikroTikSNMPAdapter: SNMP v2c/v3
    - MikroTikSSHAdapter: SSH/CLI commands
    """

    def __init__(self, connection: MikroTikConnection):
        super().__init__(connection)
        self._connection: MikroTikConnection = connection
        self._device_info: Dict[str, Any] = {}
        self._last_interface_stats: Dict[str, Dict] = {}  # For traffic delta calculation

    @property
    def connection(self) -> MikroTikConnection:
        return self._connection

    async def _execute_command(self, command: str) -> Optional[str]:
        """
        Execute a RouterOS CLI command.
        
        Override in child classes for protocol-specific implementation.
        """
        raise NotImplementedError("Subclass must implement _execute_command")

    async def _query_api(self, path: str, params: Optional[Dict] = None) -> Optional[List[Dict]]:
        """
        Query RouterOS API.
        
        Override in child classes for API-specific implementation.
        """
        raise NotImplementedError("Subclass must implement _query_api")

    async def get_system_identity(self) -> Optional[str]:
        """Get device identity/name."""
        result = await self._execute_command("/system identity print")
        if result:
            lines = result.strip().split("\n")
            for line in lines:
                if "name:" in line.lower():
                    return line.split("name:")[-1].strip()
        return None

    async def get_routeros_version(self) -> Optional[str]:
        """Get RouterOS version."""
        result = await self._execute_command("/system resource print")
        if result:
            for line in result.split("\n"):
                if "version:" in line.lower():
                    return line.split("version:")[-1].strip()
        return None

    async def get_uptime(self) -> Optional[str]:
        """Get system uptime."""
        result = await self._execute_command("/system resource print")
        if result:
            for line in result.split("\n"):
                if "uptime:" in line.lower():
                    return line.split("uptime:")[-1].strip()
        return None

    async def get_cpu_load(self) -> Optional[float]:
        """Get CPU load percentage."""
        result = await self._execute_command("/system resource cpu print")
        if result:
            for line in result.split("\n"):
                if "cpu-load:" in line.lower():
                    try:
                        return float(line.split("cpu-load:")[-1].strip().rstrip("%"))
                    except (ValueError, IndexError):
                        pass
        return None

    async def get_memory_info(self) -> Optional[Dict[str, Any]]:
        """Get memory info (total, used, free)."""
        result = await self._execute_command("/system resource print")
        if result:
            info = {}
            for line in result.split("\n"):
                if "total-memory:" in line.lower():
                    try:
                        info["total_kb"] = int(line.split("total-memory:")[-1].strip().rstrip("KiB"))
                    except (ValueError, IndexError):
                        pass
                elif "free-memory:" in line.lower():
                    try:
                        info["free_kb"] = int(line.split("free-memory:")[-1].strip().rstrip("KiB"))
                    except (ValueError, IndexError):
                        pass
            if "total_kb" in info and "free_kb" in info:
                info["used_kb"] = info["total_kb"] - info["free_kb"]
                info["usage_percent"] = (info["used_kb"] / info["total_kb"]) * 100
                return info
        return None

    async def get_interface_list(self) -> List[Dict[str, Any]]:
        """Get list of interfaces with basic info."""
        result = await self._execute_command("/interface print detail")
        interfaces = []
        if result:
            current = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("0") or line.startswith("1") or line.startswith("2") or line.startswith("3") or line.startswith("4"):
                    if current:
                        interfaces.append(current)
                    parts = line.split(" ")
                    if len(parts) >= 2:
                        current = {"index": parts[0].rstrip(";")}
                        # Parse key=value pairs
                        for part in parts[1:]:
                            if "=" in part:
                                k, v = part.split("=", 1)
                                current[k] = v
                elif "=" in line:
                    k, v = line.split("=", 1)
                    current[k] = v
            if current:
                interfaces.append(current)
        return interfaces

    async def get_interface_status(self) -> Dict[str, Dict]:
        """Get interface status (running, disabled, etc.)."""
        interfaces = await self.get_interface_list()
        status = {}
        for iface in interfaces:
            name = iface.get("name", "unknown")
            status[name] = {
                "running": iface.get("running", "false") == "true",
                "disabled": iface.get("disabled", "false") == "true",
                "type": iface.get("type", "unknown"),
                "mtu": iface.get("mtu", "1500"),
                "mac": iface.get("mac-address", ""),
            }
        return status

    async def get_interface_traffic(self) -> Dict[str, Dict]:
        """Get interface traffic counters (RX/TX bytes, packets, errors)."""
        result = await self._execute_command("/interface print stats detail")
        traffic = {}
        if result:
            current = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("0") or line.startswith("1") or line.startswith("2") or line.startswith("3") or line.startswith("4"):
                    if current:
                        name = current.get("name", "unknown")
                        traffic[name] = self._parse_traffic_data(current)
                    parts = line.split(" ")
                    if len(parts) >= 2:
                        current = {"index": parts[0].rstrip(";")}
                        for part in parts[1:]:
                            if "=" in part:
                                k, v = part.split("=", 1)
                                current[k] = v
                elif "=" in line:
                    k, v = line.split("=", 1)
                    current[k] = v
            if current:
                name = current.get("name", "unknown")
                traffic[name] = self._parse_traffic_data(current)
        return traffic

    def _parse_traffic_data(self, data: Dict) -> Dict[str, Any]:
        """Parse traffic data from interface stats."""
        result = {}
        try:
            result["rx_bytes"] = int(data.get("rx-byte", 0))
        except (ValueError, TypeError):
            result["rx_bytes"] = 0
        try:
            result["tx_bytes"] = int(data.get("tx-byte", 0))
        except (ValueError, TypeError):
            result["tx_bytes"] = 0
        try:
            result["rx_packets"] = int(data.get("rx-packet", 0))
        except (ValueError, TypeError):
            result["rx_packets"] = 0
        try:
            result["tx_packets"] = int(data.get("tx-packet", 0))
        except (ValueError, TypeError):
            result["tx_packets"] = 0
        try:
            result["rx_errors"] = int(data.get("rx-error", 0))
        except (ValueError, TypeError):
            result["rx_errors"] = 0
        try:
            result["tx_errors"] = int(data.get("tx-error", 0))
        except (ValueError, TypeError):
            result["tx_errors"] = 0
        try:
            result["rx_drops"] = int(data.get("rx-drop", 0))
        except (ValueError, TypeError):
            result["rx_drops"] = 0
        try:
            result["tx_drops"] = int(data.get("tx-drop", 0))
        except (ValueError, TypeError):
            result["tx_drops"] = 0
        return result

    async def get_pppoe_sessions(self) -> List[Dict]:
        """Get active PPPoE sessions."""
        result = await self._execute_command("/ppp active print")
        sessions = []
        if result:
            current = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("0") or line.startswith("1") or line.startswith("2") or line.startswith("3"):
                    if current:
                        sessions.append(current)
                    current = {"index": line.split()[0].rstrip(";") if line.split() else "0"}
                elif "=" in line:
                    k, v = line.split("=", 1)
                    current[k] = v
            if current:
                sessions.append(current)
        return sessions

    async def get_dhcp_leases(self) -> List[Dict]:
        """Get DHCP leases."""
        result = await self._execute_command("/ip dhcp-server lease print")
        leases = []
        if result:
            current = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("0") or line.startswith("1") or line.startswith("2") or line.startswith("3"):
                    if current:
                        leases.append(current)
                    current = {"index": line.split()[0].rstrip(";") if line.split() else "0"}
                elif "=" in line:
                    k, v = line.split("=", 1)
                    current[k] = v
            if current:
                leases.append(current)
        return leases

    async def get_arp_table(self) -> List[Dict]:
        """Get ARP table."""
        result = await self._execute_command("/ip arp print")
        arp_entries = []
        if result:
            current = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("0") or line.startswith("1") or line.startswith("2") or line.startswith("3"):
                    if current:
                        arp_entries.append(current)
                    current = {"index": line.split()[0].rstrip(";") if line.split() else "0"}
                elif "=" in line:
                    k, v = line.split("=", 1)
                    current[k] = v
            if current:
                arp_entries.append(current)
        return arp_entries

    async def get_routing_table(self) -> List[Dict]:
        """Get routing table."""
        result = await self._execute_command("/ip route print")
        routes = []
        if result:
            current = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("0") or line.startswith("1") or line.startswith("2") or line.startswith("3"):
                    if current:
                        routes.append(current)
                    current = {"index": line.split()[0].rstrip(";") if line.split() else "0"}
                elif "=" in line:
                    k, v = line.split("=", 1)
                    current[k] = v
            if current:
                routes.append(current)
        return routes

    async def get_bgp_peers(self) -> List[Dict]:
        """Get BGP peers."""
        result = await self._execute_command("/routing bgp peer print")
        peers = []
        if result:
            current = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("0") or line.startswith("1") or line.startswith("2") or line.startswith("3"):
                    if current:
                        peers.append(current)
                    current = {"index": line.split()[0].rstrip(";") if line.split() else "0"}
                elif "=" in line:
                    k, v = line.split("=", 1)
                    current[k] = v
            if current:
                peers.append(current)
        return peers

    async def get_ospf_neighbors(self) -> List[Dict]:
        """Get OSPF neighbors."""
        result = await self._execute_command("/routing ospf neighbor print")
        neighbors = []
        if result:
            current = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("0") or line.startswith("1") or line.startswith("2") or line.startswith("3"):
                    if current:
                        neighbors.append(current)
                    current = {"index": line.split()[0].rstrip(";") if line.split() else "0"}
                elif "=" in line:
                    k, v = line.split("=", 1)
                    current[k] = v
            if current:
                neighbors.append(current)
        return neighbors

    async def get_system_logs(self, lines: int = 100) -> List[Dict]:
        """Get recent system logs."""
        result = await self._execute_command(f"/log print lines={lines}")
        logs = []
        if result:
            current = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("0") or line.startswith("1") or line.startswith("2") or line.startswith("3"):
                    if current:
                        logs.append(current)
                    current = {"index": line.split()[0].rstrip(";") if line.split() else "0"}
                elif "=" in line:
                    k, v = line.split("=", 1)
                    current[k] = v
            if current:
                logs.append(current)
        return logs

    async def backup_config(self) -> Optional[str]:
        """Backup device configuration."""
        result = await self._execute_command("/export")
        return result


# ─── End of MikroTik Base Adapter ────────────────────────────────────────
