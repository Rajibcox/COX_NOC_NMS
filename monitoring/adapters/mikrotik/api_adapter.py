"""
MikroTik RouterOS API Adapter — Phase 4

Implements RouterOS native API communication over TCP.
Supports both plain and SSL/TLS connections.

CRITICAL: Read-only default mode. No automatic device modifications.
"""

import socket
import struct
import asyncio
import ssl
from typing import Optional, Dict, Any, List

from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult
from monitoring.adapters.mikrotik.base import MikroTikConnection, MikroTikBaseAdapter


class RouterOSAPIAdapter(MikroTikBaseAdapter):
    """
    MikroTik RouterOS API adapter using native API protocol.
    
    Communicates over TCP port 8728 (plain) or 8729 (SSL).
    Supports sentence-based protocol with length-prefixed words.
    """

    def __init__(self, connection: MikroTikConnection):
        super().__init__(connection)
        self._socket: Optional[socket.socket] = None
        self._reader: Optional[asyncio.StreamReader] = None
        self._writer: Optional[asyncio.StreamWriter] = None
        self._authenticated = False

    async def connect(self) -> bool:
        """Connect to RouterOS API."""
        try:
            host = self._connection.host
            port = self._connection.api_ssl_port if self._connection.use_ssl else self._connection.api_port
            
            # Create SSL context if needed
            ssl_context = None
            if self._connection.use_ssl:
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE  # For self-signed certs
            
            # Connect
            self._reader, self._writer = await asyncio.open_connection(
                host, port, ssl=ssl_context
            )
            
            # Authenticate
            self._authenticated = await self._authenticate()
            
            if self._authenticated:
                self._connected = True
                self._clear_error()
                return True
            else:
                await self.disconnect()
                return False
                
        except Exception as e:
            self._set_error(f"Connection failed: {str(e)}")
            await self.disconnect()
            return False

    async def disconnect(self) -> None:
        """Disconnect from RouterOS API."""
        if self._writer:
            try:
                self._writer.close()
                await self._writer.wait_closed()
            except Exception:
                pass
        self._writer = None
        self._reader = None
        self._authenticated = False
        self._connected = False

    async def _authenticate(self) -> bool:
        """Authenticate using username/password."""
        try:
            username = self._connection.api_username or "admin"
            password = self._connection.api_password or ""
            
            # Send login command
            await self._send_sentence(["/login", f"=name={username}", f"=password={password}"])
            
            # Read response
            response = await self._read_sentence()
            
            if response and response[0] == "!done":
                return True
            elif response and response[0] == "!trap":
                error = response[1] if len(response) > 1 else "Authentication failed"
                self._set_error(f"Auth failed: {error}")
                return False
            
            return False
        except Exception as e:
            self._set_error(f"Authentication error: {str(e)}")
            return False

    async def _send_sentence(self, words: List[str]) -> None:
        """Send a RouterOS API sentence (list of words)."""
        if not self._writer:
            raise RuntimeError("Not connected")
        
        # Encode each word as length-prefixed string
        for word in words:
            encoded = word.encode("utf-8")
            length = len(encoded)
            # Encode length as varint (7 bits per byte, MSB continuation)
            length_bytes = self._encode_length(length)
            self._writer.write(length_bytes + encoded)
        
        # End of sentence (zero-length word)
        self._writer.write(b"\x00")
        await self._writer.drain()

    async def _read_sentence(self) -> List[str]:
        """Read a RouterOS API sentence (list of words)."""
        if not self._reader:
            raise RuntimeError("Not connected")
        
        words = []
        while True:
            length = await self._read_length()
            if length == 0:
                break  # End of sentence
            if length is None:
                raise RuntimeError("Connection closed")
            
            data = await self._reader.readexactly(length)
            words.append(data.decode("utf-8"))
        
        return words

    def _encode_length(self, length: int) -> bytes:
        """Encode length as RouterOS varint."""
        if length < 0x80:
            return bytes([length])
        elif length < 0x4000:
            return bytes([0x80 | (length >> 8), length & 0xFF])
        elif length < 0x200000:
            return bytes([0xC0 | (length >> 16), (length >> 8) & 0xFF, length & 0xFF])
        elif length < 0x10000000:
            return bytes([0xE0 | (length >> 24), (length >> 16) & 0xFF, (length >> 8) & 0xFF, length & 0xFF])
        else:
            return bytes([0xF0, (length >> 24) & 0xFF, (length >> 16) & 0xFF, (length >> 8) & 0xFF, length & 0xFF])

    async def _read_length(self) -> Optional[int]:
        """Read RouterOS varint length."""
        if not self._reader:
            return None
        
        first = await self._reader.readexactly(1)
        if not first:
            return None
        
        b = first[0]
        if b == 0:
            return 0  # End of sentence
        
        if b < 0x80:
            return b
        elif b < 0xC0:
            second = await self._reader.readexactly(1)
            return ((b & 0x3F) << 8) | second[0]
        elif b < 0xE0:
            rest = await self._reader.readexactly(2)
            return ((b & 0x1F) << 16) | (rest[0] << 8) | rest[1]
        elif b < 0xF0:
            rest = await self._reader.readexactly(3)
            return ((b & 0x0F) << 24) | (rest[0] << 16) | (rest[1] << 8) | rest[2]
        else:
            rest = await self._reader.readexactly(4)
            return (rest[0] << 24) | (rest[1] << 16) | (rest[2] << 8) | rest[3]

    async def discover_capabilities(self) -> Dict[str, bool]:
        """Probe device to determine supported capabilities."""
        if not self._connected:
            return {"routeros_api": False}
        
        caps = {"routeros_api": True}
        
        # Test various capabilities
        try:
            # System identity
            identity = await self._execute_command("/system identity print")
            if identity:
                caps["system_identity"] = True
            
            # Resource info
            resource = await self._execute_command("/system resource print")
            if resource:
                caps["system_resource"] = True
                caps["cpu_monitoring"] = True
                caps["memory_monitoring"] = True
            
            # Interface info
            interfaces = await self._execute_command("/interface print")
            if interfaces:
                caps["interface_monitoring"] = True
                caps["interface_traffic"] = True
            
            # PPPoE
            pppoe = await self._execute_command("/ppp active print")
            if pppoe is not None:
                caps["pppoe_monitoring"] = True
            
            # DHCP
            dhcp = await self._execute_command("/ip dhcp-server lease print")
            if dhcp is not None:
                caps["dhcp_monitoring"] = True
            
            # Routing
            routes = await self._execute_command("/ip route print")
            if routes is not None:
                caps["routing_monitoring"] = True
            
            # BGP
            bgp = await self._execute_command("/routing bgp peer print")
            if bgp is not None:
                caps["bgp_monitoring"] = True
            
            # OSPF
            ospf = await self._execute_command("/routing ospf neighbor print")
            if ospf is not None:
                caps["ospf_monitoring"] = True
            
        except Exception:
            pass
        
        return caps

    async def collect_metrics(self) -> List[MetricResult]:
        """Collect all supported metrics from the device."""
        results = []
        
        if not self._connected:
            return [MetricResult(
                device_id=self._connection.device_id,
                capability="routeros_api",
                value=None,
                success=False,
                error="Not connected",
            )]
        
        try:
            # System identity
            identity = await self._query_api("/system/identity/print")
            results.append(MetricResult(
                device_id=self._connection.device_id,
                capability="system_identity",
                value=identity[0].get("name") if identity else None,
                source="routeros_api",
                success=bool(identity),
            ))
            
            # Resource info (CPU, memory, uptime)
            resource = await self._query_api("/system/resource/print")
            if resource:
                r = resource[0]
                results.append(MetricResult(
                    device_id=self._connection.device_id,
                    capability="uptime",
                    value=r.get("uptime"),
                    source="routeros_api",
                ))
                
                cpu_load = r.get("cpu-load")
                if cpu_load:
                    results.append(MetricResult(
                        device_id=self._connection.device_id,
                        capability="cpu_load",
                        value=float(cpu_load.rstrip("%")),
                        unit="percent",
                        source="routeros_api",
                    ))
                
                total_mem = r.get("total-memory")
                free_mem = r.get("free-memory")
                if total_mem and free_mem:
                    try:
                        total_kb = int(total_mem.rstrip("KiB"))
                        free_kb = int(free_mem.rstrip("KiB"))
                        used_kb = total_kb - free_kb
                        usage_pct = (used_kb / total_kb) * 100
                        results.append(MetricResult(
                            device_id=self._connection.device_id,
                            capability="memory_usage",
                            value=usage_pct,
                            unit="percent",
                            source="routeros_api",
                        ))
                    except (ValueError, TypeError):
                        pass
            
            # Interface traffic
            interfaces = await self._query_api("/interface/print/stats")
            if interfaces:
                for iface in interfaces:
                    name = iface.get("name", "unknown")
                    rx_bytes = int(iface.get("rx-byte", 0))
                    tx_bytes = int(iface.get("tx-byte", 0))
                    rx_errors = int(iface.get("rx-error", 0))
                    tx_errors = int(iface.get("tx-error", 0))
                    
                    results.append(MetricResult(
                        device_id=self._connection.device_id,
                        capability="interface_traffic",
                        value={"rx_bytes": rx_bytes, "tx_bytes": tx_bytes},
                        unit="bytes",
                        source="routeros_api",
                        metadata={"interface": name},
                    ))
                    
                    if rx_errors or tx_errors:
                        results.append(MetricResult(
                            device_id=self._connection.device_id,
                            capability="interface_errors",
                            value={"rx_errors": rx_errors, "tx_errors": tx_errors},
                            unit="errors",
                            source="routeros_api",
                            metadata={"interface": name},
                        ))
            
        except Exception as e:
            self._set_error(f"Collect metrics failed: {str(e)}")
            results.append(MetricResult(
                device_id=self._connection.device_id,
                capability="routeros_api",
                value=None,
                success=False,
                error=str(e),
            ))
        
        return results

    async def _execute_command(self, command: str) -> Optional[str]:
        """Execute a CLI command via API."""
        return await self._query_api(command.replace(" ", "/").replace("=", "/"))

    async def _query_api(self, path: str, params: Optional[Dict] = None) -> Optional[List[Dict]]:
        """Query RouterOS API with given path."""
        if not self._connected:
            return None
        
        try:
            words = [path]
            if params:
                for k, v in params.items():
                    words.append(f"={k}={v}")
            
            await self._send_sentence(words)
            
            # Read all response sentences
            all_results = []
            while True:
                response = await self._read_sentence()
                if not response:
                    break
                
                if response[0] == "!re":
                    # Result item
                    item = {}
                    for word in response[1:]:
                        if "=" in word:
                            k, v = word.split("=", 1)
                            item[k] = v
                    all_results.append(item)
                elif response[0] == "!done":
                    break
                elif response[0] == "!trap":
                    self._set_error(f"API trap: {response[1] if len(response) > 1 else 'unknown'}")
                    return None
                elif response[0] == "!fatal":
                    self._set_error(f"API fatal: {response[1] if len(response) > 1 else 'unknown'}")
                    return None
            
            return all_results
            
        except Exception as e:
            self._set_error(f"API query failed: {str(e)}")
            return None


# ─── End of RouterOS API Adapter ──────────────────────────────────────────
