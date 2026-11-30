"""
Wi-Fi Router Monitoring — Phase 6

Monitors customer-facing Wi-Fi routers for reachability and connected client counts.
Supports multiple vendors through adapter framework.

CRITICAL: Read-only monitoring. Customer privacy respected.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID
from dataclasses import dataclass

from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult


@dataclass
class WifiRouterInfo:
    """Information about a Wi-Fi router."""
    device_id: UUID
    vendor: str
    model: str
    firmware_version: Optional[str]
    ip_address: str
    site_id: Optional[UUID]
    last_seen: Optional[datetime] = None
    is_reachable: bool = False
    connected_clients: int = 0
    ssid_list: List[str] = None
    channel_info: Dict[str, Any] = None

    def __post_init__(self):
        if self.ssid_list is None:
            self.ssid_list = []
        if self.channel_info is None:
            self.channel_info = {}


class WifiRouterMonitor:
    """
    Monitors Wi-Fi routers for reachability and client counts.
    
    Supports multiple vendors through adapter pattern:
    - MikroTik (RouterOS API, SNMP)
    - Ubiquiti UniFi (UniFi API)
    - Generic (SNMP standard MIBs)
    """

    def __init__(self):
        self._routers: Dict[UUID, WifiRouterInfo] = {}

    def register_router(
        self,
        device_id: UUID,
        vendor: str,
        model: str,
        ip_address: str,
        site_id: Optional[UUID] = None,
        firmware_version: Optional[str] = None,
    ) -> WifiRouterInfo:
        """Register a Wi-Fi router for monitoring."""
        router = WifiRouterInfo(
            device_id=device_id,
            vendor=vendor,
            model=model,
            ip_address=ip_address,
            site_id=site_id,
            firmware_version=firmware_version,
        )
        self._routers[device_id] = router
        return router

    def unregister_router(self, device_id: UUID) -> bool:
        """Unregister a Wi-Fi router."""
        return self._routers.pop(device_id, None) is not None

    def get_router(self, device_id: UUID) -> Optional[WifiRouterInfo]:
        """Get router info."""
        return self._routers.get(device_id)

    def list_routers(self, site_id: Optional[UUID] = None) -> List[WifiRouterInfo]:
        """List all registered routers, optionally filtered by site."""
        results = list(self._routers.values())
        if site_id:
            results = [r for r in results if r.site_id == site_id]
        return results

    async def check_reachability(
        self,
        adapter: DeviceAdapter,
        device_id: UUID,
    ) -> bool:
        """
        Check if Wi-Fi router is reachable.
        
        Uses the adapter's ping capability.
        """
        router = self._routers.get(device_id)
        if not router:
            return False
        
        # Try ping via adapter
        results = await adapter.collect_metrics()
        for result in results:
            if result.capability == "ping" and result.success and result.value is not None:
                router.is_reachable = True
                router.last_seen = datetime.utcnow()
                return True
        
        router.is_reachable = False
        return False

    async def collect_client_stats(
        self,
        adapter: DeviceAdapter,
        device_id: UUID,
    ) -> Optional[int]:
        """
        Collect connected client count from Wi-Fi router.
        
        Vendor-specific implementation via adapter.
        """
        router = self._routers.get(device_id)
        if not router:
            return None
        
        if not router.is_reachable:
            await self.check_reachability(adapter, device_id)
            if not router.is_reachable:
                return None
        
        # Vendor-specific client count retrieval
        # This would be implemented in vendor-specific adapters
        # For now, return placeholder
        return None


# ─── Vendor-Specific Wi-Fi Adapters (Framework) ──────────────────────────

class MikroTikWifiAdapter:
    """
    MikroTik Wi-Fi router monitoring via RouterOS API.
    """

    @staticmethod
    async def get_connected_clients(adapter) -> int:
        """
        Get connected wireless clients from MikroTik.
        
        Uses: /interface wireless registration-table print
        """
        try:
            result = await adapter._execute_command("/interface wireless registration-table print")
            if result:
                lines = result.strip().split("\n")
                count = 0
                for line in lines:
                    if line.strip() and ("=" in line or line[0].isdigit()):
                        count += 1
                return max(0, count - 1)  # Subtract header
        except Exception:
            pass
        return 0

    @staticmethod
    async def get_ssid_list(adapter) -> List[str]:
        """Get SSID list from MikroTik wireless interfaces."""
        try:
            result = await adapter._execute_command("/interface wireless print")
            ssids = []
            if result:
                for line in result.split("\n"):
                    if "ssid=" in line:
                        parts = line.split("ssid=")
                        if len(parts) > 1:
                            ssid = parts[1].split()[0]
                            ssids.append(ssid)
            return ssids
        except Exception:
            return []


class GenericWifiAdapter:
    """
    Generic Wi-Fi monitoring via SNMP standard MIBs.
    """

    @staticmethod
    async def get_connected_clients(adapter) -> int:
        """
        Get client count via HOST-RESOURCES-MIB or vendor MIB.
        """
        # Try standard MIB for wireless clients
        # This is limited - most consumer routers don't expose this via standard MIB
        return 0


# ─── End of Wi-Fi Monitor ────────────────────────────────────────────────
