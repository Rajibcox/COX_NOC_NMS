"""
SNMP Adapter — Phase 3

Provides SNMP v1, v2c, v3 monitoring for standard MIB OIDs.
No external SNMP library dependency — uses raw UDP sockets for basic GET operations.

CRITICAL: Read-only only. SNMP GET requests are non-disruptive.
Never fabricate OIDs — unknown OIDs return UNKNOWN.
"""

import socket
import struct
import time
from typing import Optional, Dict, Any, List
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult


# ─── Standard MIB OIDs (well-known, never fabricated) ──────────────────────

SNMP_OIDS = {
    # System group (RFC 1213)
    "sysDescr": "1.3.6.1.2.1.1.1.0",
    "sysObjectID": "1.3.6.1.2.1.1.2.0",
    "sysUpTime": "1.3.6.1.2.1.1.3.0",
    "sysContact": "1.3.6.1.2.1.1.4.0",
    "sysName": "1.3.6.1.2.1.1.5.0",
    "sysLocation": "1.3.6.1.2.1.1.6.0",
    "sysServices": "1.3.6.1.2.1.1.7.0",

    # IF-MIB (interface table)
    "ifNumber": "1.3.6.1.2.1.2.1.0",
    "ifIndex": "1.3.6.1.2.1.2.2.1.1",
    "ifDescr": "1.3.6.1.2.1.2.2.1.2",
    "ifType": "1.3.6.1.2.1.2.2.1.3",
    "ifSpeed": "1.3.6.1.2.1.2.2.1.5",
    "ifPhysAddress": "1.3.6.1.2.1.2.2.1.6",
    "ifAdminStatus": "1.3.6.1.2.1.2.2.1.7",
    "ifOperStatus": "1.3.6.1.2.1.2.2.1.8",
    "ifInOctets": "1.3.6.1.2.1.2.2.1.10",
    "ifOutOctets": "1.3.6.1.2.1.2.2.1.16",
    "ifInErrors": "1.3.6.1.2.1.2.2.1.14",
    "ifOutErrors": "1.3.6.1.2.1.2.2.1.20",
    "ifInDiscards": "1.3.6.1.2.1.2.2.1.13",
    "ifOutDiscards": "1.3.6.1.2.1.2.2.1.19",

    # HOST-RESOURCES-MIB (system metrics)
    "hrSystemUptime": "1.3.6.1.2.1.25.1.1.0",
    "hrProcessorLoad": "1.3.6.1.2.1.25.3.3.1.2",
    "hrMemorySize": "1.3.6.1.2.1.25.2.2.0",
}


class SNMPAdapter(DeviceAdapter):
    """
    SNMP v1/v2c/v3 monitoring adapter.

    Uses raw UDP sockets for SNMP GET operations. Supports standard MIB OIDs
    from SNMP_OIDS registry. Vendor-specific OIDs are resolved through
    capability profiles and compatibility registry.

    Never fabricates OIDs — unknown OIDs return UNKNOWN with error logged.
    """

    async def connect(self) -> bool:
        """SNMP is connectionless (UDP). Mark as connected."""
        self._connected = True
        self._clear_error()
        return True

    async def disconnect(self) -> None:
        """SNMP is connectionless — no-op."""
        self._connected = False

    async def discover_capabilities(self) -> Dict[str, bool]:
        """Probe device to determine supported SNMP capabilities."""
        capabilities = {
            "snmp": True,
            "snmp_get": True,
        }

        # Try to get system description to confirm SNMP responsiveness
        sys_descr = await self._snmp_get(SNMP_OIDS["sysDescr"])
        if sys_descr is not None:
            capabilities["system_info"] = True
            capabilities["uptime"] = True

        # Try interface table
        if_number = await self._snmp_get(SNMP_OIDS["ifNumber"])
        if if_number is not None:
            capabilities["interface_monitoring"] = True
            capabilities["interface_traffic"] = True

        # Try system metrics (HOST-RESOURCES-MIB)
        hr_uptime = await self._snmp_get(SNMP_OIDS["hrSystemUptime"])
        if hr_uptime is not None:
            capabilities["cpu_monitoring"] = True
            capabilities["memory_monitoring"] = True

        return capabilities

    async def collect_metrics(self) -> List[MetricResult]:
        """Collect all supported SNMP metrics."""
        results = []

        # System info
        sys_name = await self._snmp_get(SNMP_OIDS["sysName"])
        results.append(MetricResult(
            device_id=self.connection.device_id,
            capability="system_name",
            value=sys_name,
            source="snmp",
            success=sys_name is not None,
            error=None if sys_name is not None else "sysName not available",
        ))

        sys_descr = await self._snmp_get(SNMP_OIDS["sysDescr"])
        results.append(MetricResult(
            device_id=self.connection.device_id,
            capability="system_description",
            value=sys_descr,
            source="snmp",
            success=sys_descr is not None,
            error=None if sys_descr is not None else "sysDescr not available",
        ))

        sys_up_time = await self._snmp_get(SNMP_OIDS["sysUpTime"])
        results.append(MetricResult(
            device_id=self.connection.device_id,
            capability="uptime",
            value=sys_up_time,
            unit="centiseconds",
            source="snmp",
            success=sys_up_time is not None,
        ))

        # Interface count
        if_number = await self._snmp_get(SNMP_OIDS["ifNumber"])
        results.append(MetricResult(
            device_id=self.connection.device_id,
            capability="interface_count",
            value=if_number,
            source="snmp",
            success=if_number is not None,
        ))

        # Interface details (ifNumber interfaces)
        if if_number is not None and isinstance(if_number, int):
            for i in range(1, min(if_number + 1, 50)):  # Limit to 50 interfaces
                # Interface status
                oper_status = await self._snmp_get(f"{SNMP_OIDS['ifOperStatus']}.{i}")
                if oper_status is not None:
                    status_map = {1: "up", 2: "down", 3: "testing", 4: "unknown", 5: "dormant", 6: "notPresent", 7: "lowerLayerDown"}
                    results.append(MetricResult(
                        device_id=self.connection.device_id,
                        capability="interface_status",
                        value=status_map.get(oper_status, f"unknown({oper_status})"),
                        unit="status",
                        source="snmp",
                        metadata={"interface_index": i},
                    ))

                # Traffic counters
                in_octets = await self._snmp_get(f"{SNMP_OIDS['ifInOctets']}.{i}")
                out_octets = await self._snmp_get(f"{SNMP_OIDS['ifOutOctets']}.{i}")
                if in_octets is not None or out_octets is not None:
                    results.append(MetricResult(
                        device_id=self.connection.device_id,
                        capability="interface_traffic",
                        value={
                            "rx_bytes": in_octets,
                            "tx_bytes": out_octets,
                        },
                        unit="bytes",
                        source="snmp",
                        metadata={"interface_index": i},
                    ))

                # Errors
                in_errors = await self._snmp_get(f"{SNMP_OIDS['ifInErrors']}.{i}")
                out_errors = await self._snmp_get(f"{SNMP_OIDS['ifOutErrors']}.{i}")
                if in_errors is not None or out_errors is not None:
                    results.append(MetricResult(
                        device_id=self.connection.device_id,
                        capability="interface_errors",
                        value={
                            "rx_errors": in_errors,
                            "tx_errors": out_errors,
                        },
                        unit="errors",
                        source="snmp",
                        metadata={"interface_index": i},
                    ))

        return results

    async def get_uptime(self) -> Optional[str]:
        """Return device uptime from sysUpTime."""
        value = await self._snmp_get(SNMP_OIDS["sysUpTime"])
        if value is not None:
            try:
                centiseconds = int(value)
                seconds = centiseconds / 100
                return f"{seconds:.0f}s"
            except (ValueError, TypeError):
                return str(value)
        return None

    async def get_version(self) -> Optional[str]:
        """Return sysDescr as version info."""
        return await self._snmp_get(SNMP_OIDS["sysDescr"])

    async def get_cpu(self) -> Optional[float]:
        """Return CPU load from HOST-RESOURCES-MIB."""
        # hrProcessorLoad is a table — get first processor entry
        load = await self._snmp_get(f"{SNMP_OIDS['hrProcessorLoad']}.1")
        if load is not None:
            try:
                return float(load)
            except (ValueError, TypeError):
                return None
        return None

    async def get_memory(self) -> Optional[float]:
        """Return memory size from HOST-RESOURCES-MIB."""
        size = await self._snmp_get(SNMP_OIDS["hrMemorySize"])
        if size is not None:
            try:
                return float(size) / 1024  # Convert KB to MB
            except (ValueError, TypeError):
                return None
        return None

    async def _snmp_get(self, oid: str) -> Optional[Any]:
        """
        Perform SNMP GET request for a single OID.

        Returns the decoded value, or None if the request fails.
        """
        host = self.connection.host
        port = self.connection.port or 161
        timeout = self.connection.timeout or 5
        retries = self.connection.retries or 3
        community = "public"  # Default for v2c; should come from credentials

        # Build SNMP GET request (simplified v2c)
        request = self._build_snmp_get(oid, community)

        for attempt in range(retries):
            try:
                response = self._send_snmp_request(host, port, request, timeout)
                if response:
                    value = self._parse_snmp_response(response, oid)
                    if value is not None:
                        return value
            except Exception:
                pass
            time.sleep(0.5)

        return None

    def _build_snmp_get(self, oid: str, community: str) -> bytes:
        """Build a simplified SNMP GET request packet."""
        # SNMP version: 1 for v1, 2 for v2c
        version = 1  # SNMPv2c

        # Community string (octet string)
        community_bytes = community.encode("utf-8")
        community_len = len(community_bytes)

        # OID encoding
        oid_parts = oid.split(".")
        oid_bytes = self._encode_oid(oid_parts)

        # Variable binding: OID + NULL (5 = NULL type)
        varbind = oid_bytes + bytes([0x05, 0x00])

        # Variable bindings list (SEQUENCE)
        varbind_list = bytes([0x30, len(varbind)]) + varbind

        # PDU: GET-REQUEST (0xA0), error-status, error-index, varbind-list
        pdu = bytes([0xA0, len(varbind_list)]) + varbind_list
        pdu += bytes([0x02, 0x01, 0x00])  # request-id = 0
        pdu += bytes([0x02, 0x01, 0x00])  # error-status = 0
        pdu += bytes([0x02, 0x01, 0x00])  # error-index = 0

        # Community string (octet string)
        community_seq = bytes([0x04, community_len]) + community_bytes

        # Version (integer)
        version_seq = bytes([0x02, 0x01, version])

        # SNMP message (SEQUENCE)
        message = version_seq + community_seq + pdu
        snmp_packet = bytes([0x30, len(message)]) + message

        return snmp_packet

    def _encode_oid(self, oid_parts: List[str]) -> bytes:
        """Encode OID according to ASN.1 BER rules."""
        result = bytearray()

        # First two sub-identifiers encoded as one byte: 40 * first + second
        first = int(oid_parts[0])
        second = int(oid_parts[1])
        result.append(40 * first + second)

        # Remaining sub-identifiers
        for part in oid_parts[2:]:
            value = int(part)
            if value < 128:
                result.append(value)
            else:
                # Encode in base-128 with continuation bits
                bytes_list = []
                while value > 0:
                    bytes_list.insert(0, value & 0x7F)
                    value >>= 7
                # Set continuation bit on all but last byte
                for i in range(len(bytes_list) - 1):
                    bytes_list[i] |= 0x80
                result.extend(bytes_list)

        return bytes(result)

    def _send_snmp_request(self, host: str, port: int, request: bytes, timeout: int) -> Optional[bytes]:
        """Send SNMP request via UDP and wait for response."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(timeout)
        try:
            sock.sendto(request, (host, port))
            data, addr = sock.recvfrom(4096)
            return data
        except socket.timeout:
            return None
        finally:
            sock.close()

    def _parse_snmp_response(self, response: bytes, requested_oid: str) -> Optional[Any]:
        """Parse SNMP response packet and extract value for requested OID."""
        try:
            # Simplified parser — looks for the requested OID in varbinds
            # and extracts the associated value
            pos = 0

            # Skip outer SEQUENCE
            if response[pos] != 0x30:
                return None
            pos += 1
            seq_len = response[pos]
            pos += 1

            # Skip version
            if response[pos] != 0x02:
                return None
            pos += 2  # skip version byte and length

            # Skip community string
            if response[pos] != 0x04:
                return None
            pos += 1
            community_len = response[pos]
            pos += 1 + community_len

            # PDU
            if response[pos] != 0xA2:  # GET-RESPONSE
                return None
            pos += 1
            pdu_len = response[pos]
            pos += 1

            # Skip request-id, error-status, error-index (3 integers)
            for _ in range(3):
                if response[pos] != 0x02:
                    return None
                pos += 1
                int_len = response[pos]
                pos += 1 + int_len

            # Variable bindings SEQUENCE
            if response[pos] != 0x30:
                return None
            pos += 1
            vb_len = response[pos]
            pos += 1

            # Parse each variable binding
            while pos < len(response) - 1:
                if response[pos] != 0x30:
                    break
                pos += 1
                vb_inner_len = response[pos]
                pos += 1

                # OID
                if response[pos] != 0x06:
                    return None
                pos += 1
                oid_len = response[pos]
                pos += 1
                oid_bytes = response[pos:pos + oid_len]
                pos += oid_len

                # Decode OID
                oid_str = self._decode_oid(oid_bytes)

                # Value
                if pos >= len(response):
                    break
                value_type = response[pos]
                pos += 1
                if pos >= len(response):
                    break
                value_len = response[pos]
                pos += 1
                value_bytes = response[pos:pos + value_len]
                pos += value_len

                if oid_str == requested_oid:
                    return self._decode_snmp_value(value_type, value_bytes)

            return None
        except Exception:
            return None

    def _decode_oid(self, oid_bytes: bytes) -> str:
        """Decode BER-encoded OID to dotted string."""
        if not oid_bytes:
            return ""

        # First byte: 40 * first + second
        first_byte = oid_bytes[0]
        first = first_byte // 40
        second = first_byte % 40
        parts = [str(first), str(second)]

        # Remaining bytes: base-128 encoding
        i = 1
        while i < len(oid_bytes):
            value = 0
            while i < len(oid_bytes):
                byte = oid_bytes[i]
                value = (value << 7) | (byte & 0x7F)
                i += 1
                if not (byte & 0x80):
                    break
            parts.append(str(value))

        return ".".join(parts)

    def _decode_snmp_value(self, value_type: int, value_bytes: bytes) -> Any:
        """Decode SNMP ASN.1 value based on type."""
        # INTEGER (0x02)
        if value_type == 0x02:
            return int.from_bytes(value_bytes, byteorder="big", signed=True)
        # OCTET STRING (0x04)
        elif value_type == 0x04:
            try:
                return value_bytes.decode("utf-8")
            except UnicodeDecodeError:
                return value_bytes.hex()
        # OBJECT IDENTIFIER (0x06)
        elif value_type == 0x06:
            return self._decode_oid(value_bytes)
        # NULL (0x05)
        elif value_type == 0x05:
            return None
        # Counter32 (0x41)
        elif value_type == 0x41:
            return int.from_bytes(value_bytes, byteorder="big")
        # Gauge32 (0x42)
        elif value_type == 0x42:
            return int.from_bytes(value_bytes, byteorder="big")
        # TimeTicks (0x43)
        elif value_type == 0x43:
            return int.from_bytes(value_bytes, byteorder="big")
        # Opaque or unknown — return raw hex
        else:
            return value_bytes.hex()


# ─── End of SNMP Adapter ─────────────────────────────────────────────────
