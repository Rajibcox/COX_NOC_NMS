"""
ICMP Adapter — Phase 3

Provides ping/ICMP reachability monitoring using Python's socket module.
No external dependencies required — works on Windows and Linux.

CRITICAL: Read-only only. ICMP echo requests are non-disruptive.
"""

import socket
import struct
import time
import os
import platform
from typing import Optional, Dict, Any, List
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult


class ICMPAdapter(DeviceAdapter):
    """
    ICMP/Ping monitoring adapter.

    Sends ICMP echo requests to determine device reachability and measure RTT.
    Uses raw sockets where available, falls back to subprocess ping otherwise.
    """

    async def connect(self) -> bool:
        """ICMP is connectionless — always 'connected'."""
        self._connected = True
        self._clear_error()
        return True

    async def disconnect(self) -> None:
        """ICMP is connectionless — no-op."""
        self._connected = False

    async def discover_capabilities(self) -> Dict[str, bool]:
        """ICMP always supports ping."""
        return {
            "ping": True,
        }

    async def collect_metrics(self) -> List[MetricResult]:
        """Collect ping RTT metric."""
        results = []

        rtt = await self.get_ping()
        results.append(MetricResult(
            device_id=self.connection.device_id,
            capability="ping",
            value=rtt,
            unit="ms",
            source="icmp",
            success=rtt is not None,
            error=None if rtt is not None else "Host unreachable",
        ))

        return results

    async def get_ping(self) -> Optional[float]:
        """
        Send ICMP echo request and return RTT in milliseconds.

        Returns None if the host is unreachable or ping fails.
        """
        host = self.connection.host
        timeout = self.connection.timeout
        count = self.connection.retries

        best_rtt: Optional[float] = None

        for attempt in range(count):
            rtt = self._single_ping(host, timeout)
            if rtt is not None:
                if best_rtt is None or rtt < best_rtt:
                    best_rtt = rtt
                break  # Success on first response
            time.sleep(0.5)

        return best_rtt

    def _single_ping(self, host: str, timeout: int) -> Optional[float]:
        """Send a single ICMP echo request and wait for reply."""
        try:
            # Try raw socket (requires appropriate privileges)
            return self._raw_ping(host, timeout)
        except (PermissionError, OSError):
            # Fall back to subprocess ping
            return self._subprocess_ping(host, timeout)

    def _raw_ping(self, host: str, timeout: int) -> Optional[float]:
        """Send ICMP echo using raw socket."""
        import select

        # Resolve hostname
        try:
            dest_addr = socket.gethostbyname(host)
        except socket.gaierror:
            return None

        # Build ICMP echo request
        icmp_type = 8  # Echo Request
        icmp_code = 0
        icmp_checksum = 0
        icmp_id = os.getpid() & 0xFFFF
        icmp_sequence = 1

        header = struct.pack("bbHHh", icmp_type, icmp_code, icmp_checksum, icmp_id, icmp_sequence)
        data = b"Q" * 56  # 56 bytes of padding
        packet = header + data

        # Calculate checksum
        icmp_checksum = self._checksum(packet)
        header = struct.pack("bbHHh", icmp_type, icmp_code, socket.htons(icmp_checksum), icmp_id, icmp_sequence)
        packet = header + data

        # Create raw socket
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
        except PermissionError:
            raise PermissionError("Raw socket requires elevated privileges")

        sock.settimeout(timeout)
        try:
            sock.sendto(packet, (dest_addr, 1))
            start_time = time.time()

            while True:
                elapsed = time.time() - start_time
                if elapsed >= timeout:
                    return None

                remaining = timeout - elapsed
                ready = select.select([sock], [], [], remaining)
                if not ready[0]:
                    return None

                recv_packet, addr = sock.recvfrom(1024)
                recv_time = time.time()

                # Parse ICMP header (skip IP header, usually 20 bytes)
                icmp_header = recv_packet[20:28]
                icmp_type, icmp_code, icmp_checksum, icmp_id_recv, icmp_seq = struct.unpack("bbHHh", icmp_header)

                if icmp_type == 0 and icmp_id_recv == icmp_id:  # Echo Reply
                    rtt_ms = (recv_time - start_time) * 1000
                    return rtt_ms
        finally:
            sock.close()

    def _subprocess_ping(self, host: str, timeout: int) -> Optional[float]:
        """Fallback: use system ping command."""
        import subprocess
        import re

        system = platform.system().lower()

        if system == "windows":
            cmd = ["ping", "-n", "1", "-w", str(timeout * 1000), host]
        else:
            cmd = ["ping", "-c", "1", "-W", str(timeout), host]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 2)
            output = result.stdout + result.stderr

            # Parse RTT from output
            # Linux: "time=12.3 ms" or "time=<1ms"
            # Windows: "time=12ms" or "time<1ms"
            match = re.search(r"time[=<](\d+(?:\.\d+)?)", output)
            if match:
                return float(match.group(1))

            return None
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            return None

    @staticmethod
    def _checksum(data: bytes) -> int:
        """Calculate ICMP checksum."""
        if len(data) % 2 == 1:
            data += b"\x00"

        total = 0
        for i in range(0, len(data), 2):
            word = (data[i] << 8) + data[i + 1]
            total += word
            total = (total & 0xFFFF) + (total >> 16)

        return ~total & 0xFFFF


# ─── End of ICMP Adapter ─────────────────────────────────────────────────
