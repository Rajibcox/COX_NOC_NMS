"""
Network Discovery Scanner — Phase 7

Implements network discovery with ICMP, SNMP, and vendor API support.
Respects configured network boundaries and rate limits.

CRITICAL: Read-only discovery. No automatic device registration without approval.
"""

import asyncio
import ipaddress
import socket
import time
from typing import Optional, Dict, Any, List, Set, Tuple
from datetime import datetime
from dataclasses import dataclass, field
from uuid import UUID, uuid4
from enum import Enum


class DiscoveryStatus(str, Enum):
    """Discovery job status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DiscoveredDeviceStatus(str, Enum):
    """Status of a discovered device in the approval workflow."""
    DISCOVERED = "discovered"
    IDENTIFIED = "identified"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    REGISTERED = "registered"


@dataclass
class DiscoveredDevice:
    """A device found during network discovery."""
    id: UUID = field(default_factory=uuid4)
    discovery_job_id: UUID = field(default_factory=uuid4)
    ip_address: str = ""
    mac_address: Optional[str] = None
    hostname: Optional[str] = None
    vendor: Optional[str] = None
    model: Optional[str] = None
    firmware_version: Optional[str] = None
    os_version: Optional[str] = None
    open_ports: List[int] = field(default_factory=list)
    snmp_sysdescr: Optional[str] = None
    snmp_sysobjectid: Optional[str] = None
    discovery_methods: List[str] = field(default_factory=list)  # ["icmp", "snmp", "api"]
    status: DiscoveredDeviceStatus = DiscoveredDeviceStatus.DISCOVERED
    confidence_score: float = 0.0  # 0.0 - 1.0
    identified_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    approved_by: Optional[UUID] = None
    registered_at: Optional[datetime] = None
    registered_device_id: Optional[UUID] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "discovery_job_id": str(self.discovery_job_id),
            "ip_address": self.ip_address,
            "mac_address": self.mac_address,
            "hostname": self.hostname,
            "vendor": self.vendor,
            "model": self.model,
            "firmware_version": self.firmware_version,
            "os_version": self.os_version,
            "open_ports": self.open_ports,
            "snmp_sysdescr": self.snmp_sysdescr,
            "snmp_sysobjectid": self.snmp_sysobjectid,
            "discovery_methods": self.discovery_methods,
            "status": self.status.value,
            "confidence_score": self.confidence_score,
            "identified_at": self.identified_at.isoformat() if self.identified_at else None,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "approved_by": str(self.approved_by) if self.approved_by else None,
            "registered_at": self.registered_at.isoformat() if self.registered_at else None,
            "registered_device_id": str(self.registered_device_id) if self.registered_device_id else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class DiscoveryJob:
    """A network discovery job."""
    id: UUID = field(default_factory=uuid4)
    organization_id: UUID = None
    name: str = ""
    description: Optional[str] = None
    target_networks: List[str] = field(default_factory=list)  # CIDR ranges
    exclude_networks: List[str] = field(default_factory=list)  # CIDR ranges to exclude
    discovery_methods: List[str] = field(default_factory=lambda: ["icmp", "snmp"])  # icmp, snmp, api
    snmp_community: Optional[str] = None
    snmp_version: str = "2c"
    snmp_port: int = 161
    scan_rate_limit: int = 100  # hosts per second
    port_scan: bool = False
    port_list: List[int] = field(default_factory=lambda: [22, 23, 80, 443, 161, 8728, 8291])
    status: DiscoveryStatus = DiscoveryStatus.PENDING
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    total_hosts: int = 0
    scanned_hosts: int = 0
    discovered_devices: int = 0
    error_message: Optional[str] = None
    created_by: UUID = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id) if self.organization_id else None,
            "name": self.name,
            "description": self.description,
            "target_networks": self.target_networks,
            "exclude_networks": self.exclude_networks,
            "discovery_methods": self.discovery_methods,
            "snmp_community": self.snmp_community,
            "snmp_version": self.snmp_version,
            "snmp_port": self.snmp_port,
            "scan_rate_limit": self.scan_rate_limit,
            "port_scan": self.port_scan,
            "port_list": self.port_list,
            "status": self.status.value,
            "scheduled_at": self.scheduled_at.isoformat() if self.scheduled_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "total_hosts": self.total_hosts,
            "scanned_hosts": self.scanned_hosts,
            "discovered_devices": self.discovered_devices,
            "error_message": self.error_message,
            "created_by": str(self.created_by) if self.created_by else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class DiscoveryScanner:
    """
    Network discovery scanner with ICMP, SNMP, and vendor API support.
    
    Features:
    - Configurable IP ranges (CIDR)
    - Multiple discovery methods (ICMP, SNMP, vendor API)
    - Rate limiting
    - Respects exclude ranges
    - Vendor identification via SNMP sysObjectID
    - Port scanning (optional)
    """

    def __init__(
        self,
        max_concurrent: int = 50,
        timeout: int = 3,
        snmp_timeout: int = 5,
    ):
        self.max_concurrent = max_concurrent
        self.timeout = timeout
        self.snmp_timeout = snmp_timeout
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._cancelled = False

    async def run_discovery(self, job: DiscoveryJob) -> List[DiscoveredDevice]:
        """Run a complete discovery job."""
        self._cancelled = False
        self._semaphore = asyncio.Semaphore(job.scan_rate_limit)
        
        devices = []
        all_ips = self._expand_target_networks(job.target_networks, job.exclude_networks)
        job.total_hosts = len(all_ips)
        
        print(f"[Discovery] Starting job {job.id}: {len(all_ips)} hosts to scan")
        
        # Process in batches
        batch_size = job.scan_rate_limit * 10
        for i in range(0, len(all_ips), batch_size):
            if self._cancelled:
                break
            
            batch = all_ips[i:i + batch_size]
            batch_devices = await self._scan_batch(batch, job)
            devices.extend(batch_devices)
            
            job.scanned_hosts += len(batch)
            job.discovered_devices = len(devices)
            job.updated_at = datetime.utcnow()
            
            # Rate limiting delay
            await asyncio.sleep(0.1)
        
        return devices

    def cancel(self):
        """Cancel the current discovery job."""
        self._cancelled = True

    def _expand_target_networks(
        self,
        target_networks: List[str],
        exclude_networks: List[str],
    ) -> List[str]:
        """Expand CIDR ranges to individual IPs, applying exclusions."""
        # Parse target networks
        target_ips = set()
        for cidr in target_networks:
            try:
                network = ipaddress.ip_network(cidr, strict=False)
                for ip in network.hosts():
                    target_ips.add(str(ip))
            except ValueError:
                # Single IP
                target_ips.add(cidr)
        
        # Parse exclude networks
        exclude_ips = set()
        for cidr in exclude_networks:
            try:
                network = ipaddress.ip_network(cidr, strict=False)
                for ip in network.hosts():
                    exclude_ips.add(str(ip))
            except ValueError:
                exclude_ips.add(cidr)
        
        # Apply exclusions
        final_ips = target_ips - exclude_ips
        
        # Sort for consistent ordering
        return sorted(final_ips, key=lambda ip: ipaddress.ip_address(ip))

    async def _scan_batch(self, ips: List[str], job: DiscoveryJob) -> List[DiscoveredDevice]:
        """Scan a batch of IPs concurrently."""
        tasks = [self._scan_host(ip, job) for ip in ips]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        devices = []
        for result in results:
            if isinstance(result, DiscoveredDevice):
                devices.append(result)
            elif isinstance(result, Exception):
                print(f"[Discovery] Scan error: {result}")
        
        return devices

    async def _scan_host(self, ip: str, job: DiscoveryJob) -> Optional[DiscoveredDevice]:
        """Scan a single host with all configured methods."""
        device = DiscoveredDevice(
            discovery_job_id=job.id,
            ip_address=ip,
        )
        
        methods_tried = 0
        
        # ICMP Ping
        if "icmp" in job.discovery_methods:
            reachable = await self._icmp_ping(ip)
            if reachable:
                device.discovery_methods.append("icmp")
                methods_tried += 1
        
        # SNMP
        if "snmp" in job.discovery_methods and methods_tried > 0:
            snmp_info = await self._snmp_query(ip, job.snmp_community, job.snmp_version, job.snmp_port)
            if snmp_info:
                device.discovery_methods.append("snmp")
                device.snmp_sysdescr = snmp_info.get("sysdescr")
                device.snmp_sysobjectid = snmp_info.get("sysobjectid")
                device.hostname = snmp_info.get("sysname")
                device.vendor = self._identify_vendor(snmp_info.get("sysobjectid"))
                methods_tried += 1
        
        # Vendor API (MikroTik RouterOS API)
        if "api" in job.discovery_methods and methods_tried > 0:
            api_info = await self._api_query(ip)
            if api_info:
                device.discovery_methods.append("api")
                device.hostname = api_info.get("hostname") or device.hostname
                device.vendor = api_info.get("vendor") or device.vendor
                device.model = api_info.get("model")
                device.firmware_version = api_info.get("firmware")
                methods_tried += 1
        
        # Port scan (if enabled)
        if job.port_scan and methods_tried > 0:
            open_ports = await self._port_scan(ip, job.port_list)
            device.open_ports = open_ports
        
        # Only return device if at least one method succeeded
        if device.discovery_methods:
            device.confidence_score = self._calculate_confidence(device)
            return device
        
        return None

    async def _icmp_ping(self, ip: str) -> bool:
        """Send ICMP echo request."""
        # Simple ping using socket
        try:
            # Use system ping for cross-platform
            import subprocess
            import platform
            
            system = platform.system().lower()
            if system == "windows":
                cmd = ["ping", "-n", "1", "-w", "1000", ip]
            else:
                cmd = ["ping", "-c", "1", "-W", "1", ip]
            
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
            return proc.returncode == 0
        except Exception:
            return False

    async def _snmp_query(
        self,
        ip: str,
        community: Optional[str],
        version: str,
        port: int,
    ) -> Optional[Dict[str, Any]]:
        """Query SNMP for basic system info."""
        if not community:
            return None
        
        try:
            # Use a simple SNMP GET for sysDescr, sysObjectID, sysName
            # This is a simplified version - in production would use pysnmp
            import subprocess
            
            oids = [
                "1.3.6.1.2.1.1.1.0",  # sysDescr
                "1.3.6.1.2.1.1.2.0",  # sysObjectID
                "1.3.6.1.2.1.1.5.0",  # sysName
            ]
            
            results = {}
            for oid in oids:
                try:
                    cmd = ["snmpget", "-v", version, "-c", community, ip, oid]
                    proc = await asyncio.create_subprocess_exec(
                        *cmd,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.DEVNULL,
                    )
                    stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=self.snmp_timeout)
                    if proc.returncode == 0:
                        output = stdout.decode().strip()
                        if "=" in output:
                            value = output.split("=", 1)[1].strip()
                            if "sysDescr" in oid:
                                results["sysdescr"] = value
                            elif "sysObjectID" in oid:
                                results["sysobjectid"] = value
                            elif "sysName" in oid:
                                results["sysname"] = value
                except Exception:
                    pass
            
            return results if results else None
        except Exception:
            return None

    def _identify_vendor(self, sysobjectid: Optional[str]) -> Optional[str]:
        """Identify vendor from sysObjectID."""
        if not sysobjectid:
            return None
        
        # Common enterprise numbers
        vendor_map = {
            "1.3.6.1.4.1.9": "Cisco",
            "1.3.6.1.4.1.14988": "MikroTik",
            "1.3.6.1.4.1.2011": "Huawei",
            "1.3.6.1.4.1.171": "D-Link",
            "1.3.6.1.4.1.11863": "Ruijie",
            "1.3.6.1.4.1.25577": "TP-Link",
            "1.3.6.1.4.1.3320": "BDCOM",
            "1.3.6.1.4.1.33029": "VSOL",
        }
        
        for prefix, vendor in vendor_map.items():
            if sysobjectid.startswith(prefix):
                return vendor
        
        return "Unknown"

    async def _api_query(self, ip: str) -> Optional[Dict[str, Any]]:
        """Try vendor-specific API queries (MikroTik RouterOS API)."""
        # Try RouterOS API on port 8728
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((ip, 8728))
            sock.close()
            
            if result == 0:
                return {
                    "vendor": "MikroTik",
                    "api_port": 8728,
                }
        except Exception:
            pass
        
        # Try UniFi API on port 8443
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((ip, 8443))
            sock.close()
            
            if result == 0:
                return {
                    "vendor": "Ubiquiti",
                    "api_port": 8443,
                }
        except Exception:
            pass
        
        return None

    async def _port_scan(self, ip: str, ports: List[int]) -> List[int]:
        """Scan common ports."""
        open_ports = []
        
        for port in ports:
            try:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(ip, port),
                    timeout=1.0
                )
                writer.close()
                await writer.wait_closed()
                open_ports.append(port)
            except Exception:
                pass
        
        return open_ports

    def _calculate_confidence(self, device: DiscoveredDevice) -> float:
        """Calculate confidence score for device identification."""
        score = 0.0
        
        if "icmp" in device.discovery_methods:
            score += 0.2
        if "snmp" in device.discovery_methods:
            score += 0.3
        if "api" in device.discovery_methods:
            score += 0.3
        
        if device.snmp_sysdescr:
            score += 0.1
        if device.snmp_sysobjectid:
            score += 0.1
        if device.hostname:
            score += 0.1
        if device.vendor and device.vendor != "Unknown":
            score += 0.1
        
        return min(score, 1.0)


# ─── End of Discovery Scanner ────────────────────────────────────────────
