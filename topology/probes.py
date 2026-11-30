"""
Multi-Point Network Probes — Phase 7

Implements network probes from multiple vantage points:
- Local gateway
- Upstream router
- Public IP
- DNS resolver
- Configured service endpoints

Collects RTT, packet loss, jitter, DNS response time, service availability.
"""

import asyncio
import socket
import time
import random
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from dataclasses import dataclass, field
from uuid import UUID, uuid4
from enum import Enum
import statistics


class ProbeType(str, Enum):
    """Types of network probes."""
    ICMP = "icmp"           # ICMP echo
    TCP = "tcp"             # TCP connect
    UDP = "udp"             # UDP echo
    DNS = "dns"             # DNS query
    HTTP = "http"           # HTTP GET
    HTTPS = "https"         # HTTPS GET


@dataclass
class ProbeTarget:
    """A probe target definition."""
    id: UUID = field(default_factory=uuid4)
    name: str = ""
    probe_type: ProbeType = ProbeType.ICMP
    target: str = ""  # IP, hostname, or URL
    port: Optional[int] = None
    interval_seconds: int = 60
    timeout_seconds: int = 5
    enabled: bool = True
    description: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ProbeResult:
    """Result of a single probe execution."""
    probe_id: UUID
    target: str
    probe_type: ProbeType
    success: bool
    rtt_ms: Optional[float] = None
    packet_loss: float = 0.0  # 0.0 - 1.0
    jitter_ms: Optional[float] = None
    error: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProbeStatistics:
    """Aggregated probe statistics over a time window."""
    probe_id: UUID
    target: str
    probe_type: ProbeType
    sample_count: int = 0
    success_count: int = 0
    min_rtt_ms: Optional[float] = None
    max_rtt_ms: Optional[float] = None
    avg_rtt_ms: Optional[float] = None
    median_rtt_ms: Optional[float] = None
    packet_loss_rate: float = 0.0
    avg_jitter_ms: Optional[float] = None
    uptime_percentage: float = 0.0
    window_start: Optional[datetime] = None
    window_end: Optional[datetime] = None


class ProbeExecutor:
    """
    Executes network probes from the local vantage point.
    
    Supports ICMP, TCP, UDP, DNS, HTTP, HTTPS probes.
    """

    async def execute(self, target: ProbeTarget) -> ProbeResult:
        """Execute a single probe against the target."""
        if target.probe_type == ProbeType.ICMP:
            return await self._icmp_probe(target)
        elif target.probe_type == ProbeType.TCP:
            return await self._tcp_probe(target)
        elif target.probe_type == ProbeType.UDP:
            return await self._udp_probe(target)
        elif target.probe_type == ProbeType.DNS:
            return await self._dns_probe(target)
        elif target.probe_type == ProbeType.HTTP:
            return await self._http_probe(target)
        elif target.probe_type == ProbeType.HTTPS:
            return await self._https_probe(target)
        else:
            return ProbeResult(
                probe_id=target.id,
                target=target.target,
                probe_type=target.probe_type,
                success=False,
                error=f"Unsupported probe type: {target.probe_type}",
            )

    async def _icmp_probe(self, target: ProbeTarget) -> ProbeResult:
        """Execute ICMP ping probe."""
        import subprocess
        import platform
        
        start = time.time()
        try:
            system = platform.system().lower()
            if system == "windows":
                cmd = ["ping", "-n", "3", "-w", str(target.timeout_seconds * 1000), target.target]
            else:
                cmd = ["ping", "-c", "3", "-W", str(target.timeout_seconds), target.target]
            
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=target.timeout_seconds + 5)
            elapsed = (time.time() - start) * 1000
            
            if proc.returncode == 0:
                output = stdout.decode()
                # Parse RTT statistics
                rtts = self._parse_ping_output(output)
                if rtts:
                    return ProbeResult(
                        probe_id=UUID(int=0),  # Will be set by caller
                        target=target.target,
                        probe_type=ProbeType.ICMP,
                        success=True,
                        rtt_ms=statistics.mean(rtts),
                        jitter_ms=self._calculate_jitter(rtts),
                        packet_loss=0.0,
                        metadata={"rtts": rtts, "raw_output": output[:200]},
                    )
            
            return ProbeResult(
                probe_id=UUID(int=0),
                target=target.target,
                probe_type=ProbeType.ICMP,
                success=False,
                error="ICMP ping failed",
                packet_loss=1.0,
            )
        except Exception as e:
            return ProbeResult(
                probe_id=UUID(int=0),
                target=target.target,
                probe_type=ProbeType.ICMP,
                success=False,
                error=str(e),
                packet_loss=1.0,
            )

    async def _tcp_probe(self, target: ProbeTarget) -> ProbeResult:
        """Execute TCP connect probe."""
        port = target.port or 80
        start = time.time()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(target.target, port),
                timeout=target.timeout_seconds
            )
            rtt = (time.time() - start) * 1000
            writer.close()
            await writer.wait_closed()
            
            return ProbeResult(
                probe_id=UUID(int=0),
                target=f"{target.target}:{port}",
                probe_type=ProbeType.TCP,
                success=True,
                rtt_ms=rtt,
                packet_loss=0.0,
            )
        except Exception as e:
            return ProbeResult(
                probe_id=UUID(int=0),
                target=f"{target.target}:{port}",
                probe_type=ProbeType.TCP,
                success=False,
                error=str(e),
                packet_loss=1.0,
            )

    async def _udp_probe(self, target: ProbeTarget) -> ProbeResult:
        """Execute UDP echo probe (simplified)."""
        # UDP is connectionless - just send and hope for response
        # For proper UDP echo, need a UDP echo server on target
        return ProbeResult(
            probe_id=UUID(int=0),
            target=target.target,
            probe_type=ProbeType.UDP,
            success=False,
            error="UDP echo not implemented - requires UDP echo server on target",
        )

    async def _dns_probe(self, target: ProbeTarget) -> ProbeResult:
        """Execute DNS query probe."""
        start = time.time()
        try:
            # Query A record for target
            await asyncio.getaddrinfo(target.target, 80)
            rtt = (time.time() - start) * 1000
            return ProbeResult(
                probe_id=UUID(int=0),
                target=target.target,
                probe_type=ProbeType.DNS,
                success=True,
                rtt_ms=rtt,
                packet_loss=0.0,
            )
        except Exception as e:
            return ProbeResult(
                probe_id=UUID(int=0),
                target=target.target,
                probe_type=ProbeType.DNS,
                success=False,
                error=str(e),
                packet_loss=1.0,
            )

    async def _http_probe(self, target: ProbeTarget) -> ProbeResult:
        """Execute HTTP GET probe."""
        import aiohttp
        
        url = target.target if target.target.startswith("http://") else f"http://{target.target}"
        start = time.time()
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=target.timeout_seconds) as response:
                    await response.read()
                    rtt = (time.time() - start) * 1000
                    return ProbeResult(
                        probe_id=UUID(int=0),
                        target=target.target,
                        probe_type=ProbeType.HTTP,
                        success=response.status < 400,
                        rtt_ms=rtt,
                        packet_loss=0.0 if response.status < 400 else 1.0,
                        metadata={"status_code": response.status},
                    )
        except Exception as e:
            return ProbeResult(
                probe_id=UUID(int=0),
                target=target.target,
                probe_type=ProbeType.HTTP,
                success=False,
                error=str(e),
                packet_loss=1.0,
            )

    async def _https_probe(self, target: ProbeTarget) -> ProbeResult:
        """Execute HTTPS GET probe."""
        import aiohttp
        
        url = target.target if target.target.startswith("https://") else f"https://{target.target}"
        start = time.time()
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=target.timeout_seconds) as response:
                    await response.read()
                    rtt = (time.time() - start) * 1000
                    return ProbeResult(
                        probe_id=UUID(int=0),
                        target=target.target,
                        probe_type=ProbeType.HTTPS,
                        success=response.status < 400,
                        rtt_ms=rtt,
                        packet_loss=0.0 if response.status < 400 else 1.0,
                        metadata={"status_code": response.status},
                    )
        except Exception as e:
            return ProbeResult(
                probe_id=UUID(int=0),
                target=target.target,
                probe_type=ProbeType.HTTPS,
                success=False,
                error=str(e),
                packet_loss=1.0,
            )

    def _parse_ping_output(self, output: str) -> List[float]:
        """Parse ping output for RTT values."""
        import re
        rtts = []
        # Match patterns like "time=12.3 ms" or "time<1ms"
        matches = re.findall(r"time[=<]([\d.]+)", output)
        for match in matches:
            try:
                rtts.append(float(match))
            except ValueError:
                pass
        return rtts

    def _calculate_jitter(self, rtts: List[float]) -> Optional[float]:
        """Calculate jitter as standard deviation of RTTs."""
        if len(rtts) < 2:
            return None
        try:
            return statistics.stdev(rtts)
        except statistics.StatisticsError:
            return None


class MultiPointProbeManager:
    """
    Manages probes from multiple vantage points.
    
    Vantage points:
    - Local (this NOC instance)
    - Upstream gateway
    - Public IP (via external service)
    - DNS resolver
    - Service endpoints
    """

    def __init__(self):
        self._probes: Dict[UUID, ProbeTarget] = {}
        self._results: Dict[UUID, List[ProbeResult]] = {}
        self._executor = ProbeExecutor()
        self._running = False
        self._task: Optional[asyncio.Task] = None

    def add_probe(self, probe: ProbeTarget) -> None:
        self._probes[probe.id] = probe
        self._results[probe.id] = []

    def remove_probe(self, probe_id: UUID) -> bool:
        self._probes.pop(probe_id, None)
        self._results.pop(probe_id, None)
        return True

    def get_probe(self, probe_id: UUID) -> Optional[ProbeTarget]:
        return self._probes.get(probe_id)

    def list_probes(self, enabled_only: bool = False) -> List[ProbeTarget]:
        probes = list(self._probes.values())
        if enabled_only:
            probes = [p for p in probes if p.enabled]
        return probes

    async def run_probe_once(self, probe_id: UUID) -> Optional[ProbeResult]:
        probe = self._probes.get(probe_id)
        if not probe or not probe.enabled:
            return None
        
        result = await self._executor.execute(probe)
        result.probe_id = probe_id
        self._results[probe_id].append(result)
        return result

    async def run_all_probes(self) -> Dict[UUID, ProbeResult]:
        results = {}
        for probe in self._probes.values():
            if probe.enabled:
                result = await self._executor.execute(probe)
                result.probe_id = probe.id
                self._results[probe.id].append(result)
                results[probe.id] = result
        return results

    def get_results(self, probe_id: UUID, limit: int = 100) -> List[ProbeResult]:
        return self._results.get(probe_id, [])[-limit:]

    def get_statistics(self, probe_id: UUID, window_minutes: int = 60) -> Optional[ProbeStatistics]:
        results = self.get_results(probe_id, limit=1000)
        if not results:
            return None
        
        # Filter by time window
        cutoff = datetime.utcnow() - timedelta(minutes=window_minutes)
        recent = [r for r in results if r.timestamp >= cutoff]
        if not recent:
            return None
        
        probe = self._probes.get(probe_id)
        if not probe:
            return None
        
        rtts = [r.rtt_ms for r in recent if r.success and r.rtt_ms is not None]
        
        return ProbeStatistics(
            probe_id=probe_id,
            target=probe.target,
            probe_type=probe.probe_type,
            sample_count=len(recent),
            success_count=sum(1 for r in recent if r.success),
            min_rtt_ms=min(rtts) if rtts else None,
            max_rtt_ms=max(rtts) if rtts else None,
            avg_rtt_ms=statistics.mean(rtts) if rtts else None,
            median_rtt_ms=statistics.median(rtts) if rtts else None,
            packet_loss_rate=1.0 - (sum(1 for r in recent if r.success) / len(recent)),
            avg_jitter_ms=statistics.mean([r.jitter_ms for r in recent if r.jitter_ms]) if any(r.jitter_ms for r in recent) else None,
            uptime_percentage=sum(1 for r in recent if r.success) / len(recent) * 100,
            window_start=recent[0].timestamp,
            window_end=recent[-1].timestamp,
        )


# ─── End of Multi-Point Probes ──────────────────────────────────────────
